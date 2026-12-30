#!/usr/bin/env python3
"""Run benchmark scenarios one after another and analyze them.

    python bench/run.py                     # every enabled scenario from scenarios.json
    python bench/run.py --only 'blocking-*' golang
    python bench/run.py --quick             # short smoke run, not for conclusions
    python bench/run.py --list
    python bench/run.py --dry-run           # print the commands, needs no Docker
"""

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze  # noqa: E402
import common  # noqa: E402

PROMETHEUS = "http://localhost:9090"
INFRA = ("mock-backend", "prometheus", "grafana")


def seconds(duration):
    """'90s', '8m', '1h30m' -> seconds."""
    parts = re.findall(r"(\d+)([smh])", duration)
    if not parts or "".join(n + u for n, u in parts) != duration:
        raise ValueError(f"bad duration {duration!r} (examples: 30s, 8m)")
    return sum(int(n) * {"s": 1, "m": 60, "h": 3600}[u] for n, u in parts)


def select(scenarios, only=None, skip=None):
    """--only picks by glob (including disabled ones); otherwise every enabled scenario."""
    if only:
        chosen = [s for s in scenarios if any(fnmatch.fnmatch(s["id"], p) for p in only)]
        unknown = [p for p in only if not any(fnmatch.fnmatch(s["id"], p) for s in scenarios)]
        if unknown:
            raise SystemExit(f"No scenario matches: {', '.join(unknown)} (see --list)")
    else:
        chosen = [s for s in scenarios if s.get("enabled", True)]
    return [s for s in chosen if not any(fnmatch.fnmatch(s["id"], p) for p in skip or [])]


def test_seconds(scenario, load):
    """How long k6 generates load for one scenario."""
    if "capacity" in scenario:
        return load["capacity_warmup_sec"] + load["capacity_step_sec"] * len(scenario["capacity"]["rates"])
    return 2 * seconds(load["ramp"]) + seconds(load["sustain"])


def plan(registry, scenario, run_id, load):
    """Everything needed to run one scenario, with no side effects."""
    sid = scenario["id"]
    pool = scenario.get("pool_size", registry["defaults"]["pool_size"])
    opts = common.java_opts(registry, scenario, f"/results/{run_id}/{sid}/gc.log")
    vus = load.get("vus_override") or scenario.get("vus", load["vus"])
    path = scenario.get("path", "/api/data")
    env = {"OUTBOUND_POOL_SIZE": str(pool), **scenario.get("env", {})}
    if opts:
        env["SUT_JAVA_OPTS"] = opts
    settings = {
        "BASE_URL": f"http://{scenario['service']}:8080",
        "SCENARIO_NAME": sid,
        "SUMMARY_PATH": f"/results/{run_id}/{sid}/k6-summary.json",
        "TARGET_PATH": path,
        "VUS": str(vus),
    }
    capacity = scenario.get("capacity")
    if capacity:
        script = "capacity-test.js"
        shape = {
            "capacity": capacity, "ramp_sec": 0, "warmup_sec": load["capacity_warmup_sec"],
            "step_sec": load["capacity_step_sec"], "settle_sec": load["capacity_settle_sec"],
        }
        settings |= {
            "RATES": ",".join(map(str, capacity["rates"])), "MAX_VUS": str(vus),
            "WARMUP_SEC": str(shape["warmup_sec"]), "STEP_SEC": str(shape["step_sec"]),
            "SETTLE_SEC": str(shape["settle_sec"]),
        }
    else:
        script = "stress-test.js"
        shape = {"ramp_sec": seconds(load["ramp"]), "sustain": load["sustain"]}
        settings |= {"RAMP": load["ramp"], "SUSTAIN": load["sustain"]}
    k6 = ["run", "--rm"]
    for key, value in settings.items():
        k6 += ["-e", f"{key}={value}"]
    k6 += ["k6", "run", f"/k6/{script}"]
    meta = {
        "id": sid, "service": scenario["service"], "compare_to": scenario.get("compare_to"),
        "java_opts": opts, "env": scenario.get("env"), "pool_size": pool,
        "path": path, "vus": vus,
        "k6_cpus": float(env.get("K6_CPUS", 1)), "mock_cpus": float(env.get("MOCK_CPUS", 1)),
    } | shape
    return {"env": env, "up": ["up", "-d", "--no-deps", "--force-recreate", scenario["service"]],
            "k6": k6, "meta": meta}


class Docker:
    def __init__(self, dry_run):
        self.dry_run = dry_run

    def run(self, args, env=None, check=True, capture=False):
        if self.dry_run:
            prefix = "".join(f"{k}={v!r} " for k, v in (env or {}).items())
            print(f"  $ {prefix}{' '.join(args)}")
            return subprocess.CompletedProcess(args, 0, "", "")
        result = subprocess.run(args, cwd=common.ROOT, env={**os.environ, **(env or {})},
                                capture_output=capture, text=True, encoding="utf-8", errors="replace")
        if check and result.returncode:
            raise RuntimeError(f"command failed ({result.returncode}): {' '.join(args)}\n{result.stderr or ''}")
        return result

    def compose(self, *args, **kwargs):
        profiles = []
        for service in common.SERVICES:
            profiles += ["--profile", service.removeprefix("bff-")]
        return self.run(["docker", "compose", *profiles, *args], **kwargs)

    def inspect(self, container, template):
        return self.run(["docker", "inspect", "-f", template, container], capture=True).stdout.strip()


def clock_skew(daemon_time, host_time):
    """Seconds the Docker VM clock is ahead of the host; daemon_time is `docker info` SystemTime."""
    stamp = re.sub(r"(\.\d{6})\d+", r"\1", daemon_time.replace("Z", "+00:00"))
    return datetime.fromisoformat(stamp).timestamp() - host_time


def check_clock(docker):
    """A skewed Docker VM gets its clock stepped back and forth, which corrupts latencies."""
    samples = []
    for _ in range(3):
        raw = docker.run(["docker", "info", "--format", "{{.SystemTime}}"], capture=True).stdout.strip()
        samples.append(clock_skew(raw, time.time()))
        time.sleep(2)
    skew = max(samples, key=abs)
    if abs(skew) > 2:
        raise SystemExit(f"The Docker clock differs from this computer's clock by {skew:+.0f}s. "
                         "Sync the computer clock (Windows: Settings > Time & language > Date & time > "
                         "Sync now), restart Docker Desktop, then run again. --ignore-clock overrides.")


def parse_stats(line, service):
    """One `docker stats` JSON line -> CPU and memory, or None for unrelated containers."""
    raw = json.loads(line)
    name = "k6" if "-k6-run-" in raw["Name"] else raw["Name"]
    memory = re.match(r"([\d.]+)\s*([KMG]i?)?B", raw["MemUsage"], re.IGNORECASE)
    if name not in (service, "mock-backend", "k6") or not memory or not raw["CPUPerc"].rstrip("%").strip("-"):
        return None
    scale = {"": 1 / 1048576, "K": 1 / 1024, "M": 1, "G": 1024}[(memory[2] or "")[:1].upper()]
    return {"name": name, "cpu_pct": float(raw["CPUPerc"].rstrip("%")), "mem_mb": float(memory[1]) * scale}


class ResourceSampler(threading.Thread):
    """Records container CPU and memory, to tell which part of the setup was the limit."""

    def __init__(self, docker, service):
        super().__init__(daemon=True)
        self.docker, self.service, self.samples, self.stopped = docker, service, [], threading.Event()

    def run(self):
        while not self.stopped.is_set():
            output = self.docker.run(["docker", "stats", "--no-stream", "--format", "{{json .}}"],
                                     capture=True, check=False).stdout
            for line in output.splitlines():
                if sample := parse_stats(line, self.service):
                    self.samples.append({"time": time.time()} | sample)
            self.stopped.wait(3)

    def finish(self):
        self.stopped.set()
        self.join(timeout=15)
        return self.samples


def wait_until(check, what, timeout=120):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if check():
                return
        except (OSError, RuntimeError):
            pass
        time.sleep(2)
    raise RuntimeError(f"timed out waiting for {what}")


def http_get(url):
    with urllib.request.urlopen(url, timeout=10) as response:
        return response.read()


def export_metrics(application, start, end, base_url=PROMETHEUS):
    """Run every dashboard query over the test window."""
    exported = []
    for query in common.dashboard_queries(application):
        params = urllib.parse.urlencode({"query": query["expr"], "start": start, "end": end, "step": 5})
        data = json.loads(http_get(f"{base_url}/api/v1/query_range?{params}"))
        for series in data["data"]["result"]:
            legend = re.sub(r"\{\{(\w+)\}\}", lambda m: series["metric"].get(m[1], ""), query["legend"])
            exported.append(query | {"legend": legend, "values": series["values"]})
    return exported


def run_scenario(docker, spec, folder):
    meta, service = spec["meta"], spec["meta"]["service"]
    started = False
    try:
        docker.compose("rm", "-sf", *common.SERVICES)
        if not docker.dry_run:
            folder.mkdir(parents=True, exist_ok=True)
            folder.chmod(0o777)  # the JVM runs as a non-root user and writes gc.log here
        # recreated only when this scenario needs a different mock size than the last one
        docker.compose("up", "-d", "--wait", "mock-backend", env=spec["env"])
        docker.compose(*spec["up"], env=spec["env"])
        started = True
        if not docker.dry_run:
            wait_until(lambda: docker.inspect(service, "{{.State.Health.Status}}") == "healthy",
                       f"{service} to become healthy")
        meta["start"] = time.time()
        sampler = ResourceSampler(docker, service)
        if not docker.dry_run:
            sampler.start()
        k6 = docker.compose(*spec["k6"], env=spec["env"], check=False)
        meta["end"] = time.time()
        if not docker.dry_run:
            (folder / "resources.json").write_text(json.dumps(sampler.finish()), encoding="utf-8")
        # 99 = k6 thresholds crossed; the data is still complete
        meta["status"] = "ok" if k6.returncode in (0, 99) else "failed"
        meta["thresholds_passed"] = k6.returncode == 0
        if k6.returncode not in (0, 99):
            meta["error"] = f"k6 exited with code {k6.returncode}"
        if not docker.dry_run:
            summary = analyze.load_json(folder / "k6-summary.json")
            if summary:  # k6's own clock is more exact than ours (no container start-up)
                run = summary["test_run"]
                meta["end"] = datetime.fromisoformat(run["timestamp"].replace("Z", "+00:00")).timestamp()
                meta["start"] = meta["end"] - run["test_duration_sec"]
            time.sleep(6)  # let Prometheus scrape the last samples
            metrics = export_metrics(service, meta["start"], meta["end"])
            (folder / "metrics.json").write_text(json.dumps(metrics), encoding="utf-8")
    except (RuntimeError, OSError, ValueError, KeyError) as error:
        meta["status"], meta["error"] = "failed", str(error)
        print(f"  FAILED: {error}")
    finally:
        if started and not docker.dry_run:
            state = docker.run(["docker", "inspect", "-f", "{{.State.OOMKilled}} {{.RestartCount}}", service],
                               capture=True, check=False).stdout.split()
            if len(state) == 2:
                meta["oom_killed"], meta["restarts"] = state[0] == "true", int(state[1])
            logs = docker.compose("logs", "--no-color", "--tail", "500", service, capture=True, check=False)
            (folder / "container.log").write_text(logs.stdout + logs.stderr, encoding="utf-8")
        docker.compose("rm", "-sf", service, check=False)
        if not docker.dry_run:
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", nargs="+", metavar="PATTERN", help="scenario ids or globs to run")
    parser.add_argument("--skip", nargs="+", metavar="PATTERN", help="scenario ids or globs to leave out")
    parser.add_argument("--list", action="store_true", help="list scenarios and exit")
    parser.add_argument("--dry-run", action="store_true", help="print commands without running anything")
    parser.add_argument("--quick", action="store_true", help="short load and cooldown, only to check the setup")
    parser.add_argument("--vus", type=int)
    parser.add_argument("--sustain", help="e.g. 3m")
    parser.add_argument("--no-build", action="store_true", help="reuse existing images")
    parser.add_argument("--ignore-clock", action="store_true", help="run even if the Docker clock is off")
    args = parser.parse_args(argv)

    registry = common.load_registry()
    if args.list:
        for scenario in registry["scenarios"]:
            state = "" if scenario.get("enabled", True) else "  (disabled: run with --only)"
            print(f"{scenario['id']:32} {scenario['service']:14} {scenario.get('gc', '-')}{state}")
        return 0

    chosen = select(registry["scenarios"], args.only, args.skip)
    if not chosen:
        raise SystemExit("Nothing to run.")
    load = dict(registry["defaults"])
    if args.quick:
        load |= {"ramp": "10s", "sustain": "1m", "cooldown_sec": 5,
                 "capacity_warmup_sec": 10, "capacity_step_sec": 15, "capacity_settle_sec": 5}
    load |= {k: v for k, v in (("vus_override", args.vus), ("sustain", args.sustain)) if v}

    docker = Docker(args.dry_run)
    run_id = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = common.RESULTS / run_id
    minutes = sum(test_seconds(s, load) + load["cooldown_sec"] + 45 for s in chosen) / 60
    print(f"Run {run_id}: {len(chosen)} scenario(s), about {minutes:.0f} minutes")

    if not args.dry_run:
        if docker.run(["docker", "info"], capture=True, check=False).returncode:
            raise SystemExit("Docker is not reachable. Start Docker Desktop, or use --dry-run.")
        if not args.ignore_clock:
            check_clock(docker)
        run_dir.mkdir(parents=True)

    services = sorted({s["service"] for s in chosen})
    if not args.no_build:
        docker.compose("build", "mock-backend", *services)
    docker.compose("rm", "-sf", *common.SERVICES)
    docker.compose("up", "-d", "--wait", *INFRA)
    if not args.dry_run:
        wait_until(lambda: http_get(f"{PROMETHEUS}/-/ready"), "Prometheus")

    done = []
    for number, scenario in enumerate(chosen, 1):
        print(f"\n=== [{number}/{len(chosen)}] {scenario['id']} ===")
        done.append(scenario["id"])
        if not args.dry_run:  # written first so an interrupted run can still be analyzed
            (run_dir / "manifest.json").write_text(
                json.dumps({"run_id": run_id, "load": load, "scenarios": done}, indent=2), encoding="utf-8")
        run_scenario(docker, plan(registry, scenario, run_id, load), run_dir / scenario["id"])
        if number < len(chosen) and not args.dry_run:
            time.sleep(load["cooldown_sec"])

    if args.dry_run:
        return 0
    report = analyze.analyze_run(run_dir)
    print(f"\nReport: {report}\nAsk an AI to analyze it, e.g. in Claude Code: /analyze-bench")
    failed = [s for s in done if analyze.load_json(run_dir / s / "meta.json").get("status") != "ok"]
    if failed:
        print(f"Failed scenarios: {', '.join(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
