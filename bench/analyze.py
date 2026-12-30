#!/usr/bin/env python3
"""Turn a benchmark run folder into a compact report that an AI (or a human) can read.

    python bench/analyze.py                 # latest run in results/
    python bench/analyze.py results/<run>   # a specific run

Writes report.md and report.json into the run folder. Needs no Docker.
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

LOG_LINE = re.compile(r"^\[(?P<time>[^\]]+)\]\[[^\]]+\]\[[^\]]+\]\[(?P<tags>[^\]]+)\] (?P<msg>.*)$")
PARALLEL_PAUSE = re.compile(
    r"GC\(\d+\) Pause (?P<kind>Young|Full) .*?(?P<before>\d+)M->(?P<after>\d+)M\(\d+M\) (?P<ms>[\d.]+)ms$")
ZGC_PAUSE = re.compile(r"GC\(\d+\) .*Pause .*?(?P<ms>[\d.]+)ms$")
ZGC_CYCLE = re.compile(r"GC\(\d+\) (?P<kind>Major|Minor) Collection .*->.* (?P<sec>[\d.]+)s$")
ALLOC_STALL = re.compile(r"Allocation Stall \(.*\) (?P<ms>[\d.]+)ms")


def percentile(values, q):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(len(ordered) * q))] if ordered else None


def mean(values):
    return sum(values) / len(values) if values else None


def parse_time(stamp):
    return datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%S.%f%z").timestamp()


def parse_gc_logs(files, window=None):
    """Summarise unified JVM GC logs (ParallelGC or ZGC), optionally within a time window."""
    pauses, full, cycles, stalls = [], [], {"Major": [], "Minor": []}, []
    after_full = []
    for path in files:
        with open(path, encoding="utf-8", errors="replace") as handle:
            for line in handle:
                match = LOG_LINE.match(line.rstrip())
                if not match:
                    continue
                if window and not window[0] <= parse_time(match["time"]) <= window[1]:
                    continue
                tags, msg = match["tags"].strip(), match["msg"]
                if tags == "gc":
                    if pause := PARALLEL_PAUSE.search(msg):
                        pauses.append(float(pause["ms"]))
                        if pause["kind"] == "Full":
                            full.append(float(pause["ms"]))
                            after_full.append(int(pause["after"]))
                    elif cycle := ZGC_CYCLE.search(msg):
                        cycles[cycle["kind"]].append(float(cycle["sec"]) * 1000)
                    elif stall := ALLOC_STALL.search(msg):
                        stalls.append(float(stall["ms"]))
                elif tags == "gc,phases" and (pause := ZGC_PAUSE.search(msg)):
                    pauses.append(float(pause["ms"]))
    if not (pauses or cycles["Major"] or cycles["Minor"]):
        return None
    return {
        "pauses": len(pauses),
        "pause_total_ms": round(sum(pauses), 2),
        "pause_avg_ms": round(mean(pauses), 3) if pauses else None,
        "pause_p99_ms": round(percentile(pauses, 0.99), 3) if pauses else None,
        "pause_max_ms": round(max(pauses), 3) if pauses else None,
        "full_gcs": len(full),
        "full_gc_max_ms": round(max(full), 3) if full else 0,
        "heap_after_last_full_gc_mb": after_full[-1] if after_full else None,
        "zgc_major_cycles": len(cycles["Major"]),
        "zgc_minor_cycles": len(cycles["Minor"]),
        "allocation_stalls": len(stalls),
        "allocation_stall_max_ms": round(max(stalls), 2) if stalls else 0,
    }


def series_stats(points, window):
    """Stats of one Prometheus series [[ts, "value"], ...] over the steady-state window."""
    values = []
    for ts, raw in points:
        value = float(raw)
        finite = value == value and abs(value) != float("inf")
        if finite and (not window or window[0] <= ts <= window[1]):
            values.append(value)
    if not values:
        return None
    third = max(1, len(values) // 3)
    return {
        "avg": mean(values),
        "p95": percentile(values, 0.95),
        "max": max(values),
        "first_third": mean(values[:third]),
        "last_third": mean(values[-third:]),
    }


def steady_window(meta):
    """Exclude ramp up and ramp down from server-side numbers."""
    if not meta.get("start") or not meta.get("end"):
        return None
    ramp = meta.get("ramp_sec", 0)
    start, end = meta["start"] + ramp, meta["end"] - ramp
    return (start, end) if end > start else (meta["start"], meta["end"])


def analyze_capacity(meta, k6):
    """Last rate the service sustained before the first step that failed."""
    slo = meta["capacity"]["slo_p95_ms"]
    steps, max_rate, first_failure = [], 0, None
    for step in k6["steps"]:
        reasons = []
        if step["achieved"] < 0.97 * step["rate"]:
            reasons.append(f"only {step['achieved']:,.0f} req/s done")
        if step["failed_rate"] > 0.01:
            reasons.append(f"{100 * step['failed_rate']:.1f}% failed")
        if step["latency_ms"]["p95"] > slo:
            reasons.append(f"p95 {step['latency_ms']['p95']:,.0f} ms over the {slo} ms goal")
        if first_failure is None:
            if reasons:
                first_failure = step["rate"]
            else:
                max_rate = step["rate"]
        steps.append(step | {"problems": reasons})
    return {"max_rate": max_rate, "first_failing_rate": first_failure, "steps": steps}


def capacity_window(meta, capacity):
    """Time from the first step to the end of the first failing one."""
    if not meta.get("start"):
        return None
    rates = meta["capacity"]["rates"]
    last = rates.index(capacity["first_failing_rate"]) if capacity["first_failing_rate"] else len(rates) - 1
    begin = meta["start"] + meta["warmup_sec"]
    return begin, begin + (last + 1) * meta["step_sec"]


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def analyze_scenario(folder):
    meta = load_json(folder / "meta.json") or {"id": folder.name}
    k6 = load_json(folder / "k6-summary.json")
    capacity = analyze_capacity(meta, k6) if meta.get("capacity") and k6 else None
    window = capacity_window(meta, capacity) if capacity else steady_window(meta)
    resources = {}
    for sample in load_json(folder / "resources.json") or []:
        if not window or window[0] <= sample["time"] <= window[1]:
            resources.setdefault(sample["name"], []).append(sample)
    series = []
    for item in load_json(folder / "metrics.json") or []:
        stats = series_stats(item["values"], window)
        if stats:
            series.append({k: item[k] for k in ("panel", "legend", "unit", "expr")} | stats)
    gc = parse_gc_logs(sorted(folder.glob("gc.log*")), window)

    def find(*needles, field="avg", reduce=sum):
        found = [s[field] for s in series if any(n in s["expr"] for n in needles)]
        return reduce(found) if found else None

    def exact(panel, legend, field="avg"):
        return next((s[field] for s in series if s["panel"] == panel and s["legend"] == legend), None)

    duration = window[1] - window[0] if window else None
    cpu = find("process_cpu_usage", "process_cpu_seconds_total", reduce=max)
    alloc = find("jvm_gc_memory_allocated_bytes_total", "go_memstats_alloc_bytes_total", reduce=max)
    promoted = find("jvm_gc_memory_promoted_bytes_total", reduce=max)
    heap = exact("Total Heap Used vs Max", "Heap used", "max") or exact("Go Heap", "Heap in use", "max")
    def latency(legend):
        return next((s["avg"] for s in series
                     if "Request Latency" in s["panel"] and s["legend"] == legend), None)

    headline = {}
    if k6:
        total = k6["requests"]["total"]
        failed = total - k6["status_codes"]["2xx"]
        headline = {
            "req_per_sec": k6["requests"]["rate_per_sec"],
            "p50_ms": k6["latency_ms"]["p50"],
            "p95_ms": k6["latency_ms"]["p95"],
            "p99_ms": k6["latency_ms"]["p99"],
            "max_ms": k6["latency_ms"]["max"],
            "min_ms": k6["latency_ms"].get("min"),
            "error_pct": 100 * max(failed / total if total else 0, k6["errors"]["error_rate"]),
            "requests": total,
        }
    headline |= {
        "service_p95_ms": latency("p95"),
        "service_p99_ms": latency("p99"),
        "cpu_pct": None if cpu is None else 100 * cpu,
        "alloc_mb_s": None if alloc is None else alloc / 1048576,
        "promoted_mb_s": None if promoted is None else promoted / 1048576,
        "container_mb": max((s["mem_mb"] for s in resources.get(meta.get("service"), [])), default=None),
        "heap_max_mb": None if heap is None else heap / 1048576,
    }
    if gc and duration:
        headline |= {
            "gc_pauses_per_sec": gc["pauses"] / duration,
            "gc_pause_avg_ms": gc["pause_avg_ms"],
            "gc_pause_max_ms": gc["pause_max_ms"],
            "gc_pause_time_pct": 100 * gc["pause_total_ms"] / 1000 / duration,
            "full_gcs": gc["full_gcs"],
        }
    else:
        go_pause = find("rate(go_gc_duration_seconds_sum", reduce=max)
        headline["gc_pause_avg_ms"] = go_pause

    result = {"meta": meta, "headline": headline, "gc_log": gc, "k6": k6, "series": series,
              "capacity": capacity,
              "helper_cpu": {name: percentile([s["cpu_pct"] for s in resources[name]], 0.95)
                             for name in ("mock-backend", "k6") if name in resources}}
    result["findings"] = findings(result)
    return result


def findings(result):
    """Rule-based observations. 'INVALID' means the numbers must not be compared."""
    meta, head, gc, series = result["meta"], result["headline"], result["gc_log"], result["series"]
    notes = []
    if meta.get("status", "ok") != "ok":
        notes.append(f"INVALID: run status is {meta['status']!r}: {meta.get('error', 'see container.log')}")
    if meta.get("oom_killed") or meta.get("restarts"):
        notes.append("INVALID: the SUT container was OOM-killed or restarted during the run")
    if result["k6"] is None:
        notes.append("INVALID: no k6 summary")
    elif result["capacity"]:
        if result["capacity"]["first_failing_rate"] is None:
            notes.append("NOTE: the service never broke; add higher rates to find its limit")
        elif not result["capacity"]["max_rate"]:
            notes.append("WARNING: the first rate already failed; add lower rates")
        recovered = [s["rate"] for s in result["capacity"]["steps"]
                     if not s["problems"] and s["rate"] > (result["capacity"]["first_failing_rate"] or float("inf"))]
        if recovered:
            notes.append(f"WARNING: {max(recovered):,} req/s passed after a lower rate failed; "
                         "the limit is uncertain, run this scenario again")
    elif head["error_pct"] > 1:
        notes.append(f"INVALID: {head['error_pct']:.1f}% of requests failed; fast failures distort latency and GC load")
    if -1000 < (head.get("min_ms") or 0) < 0:
        notes.append("WARNING: small clock corrections during the test gave a few requests a negative time; "
                     "ignore k6's p99 and maximum and use the service timers")
    elif (head.get("min_ms") or 0) < 0:
        notes.append("INVALID: negative latencies, so the clock jumped during the test; "
                     "fix the host clock and run again")
    for name, limit in (("mock-backend", meta.get("mock_cpus")), ("k6", meta.get("k6_cpus"))):
        used = result["helper_cpu"].get(name)
        if used and limit and used > 85 * limit:
            notes.append(f"WARNING: {name} used {used / limit:.0f}% of its CPU limit; "
                         "it may be the bottleneck instead of the service")
    if not series:
        notes.append("WARNING: no Prometheus series; server-side columns are empty")

    def avg_of(*needles):
        found = [s for s in series if any(n in s["expr"] for n in needles) and "/" not in s["expr"]]
        return found[0]["avg"] if found else None

    pending = avg_of("httpclient_pool_pending", "pending_connections")
    if pending is not None and pending > 1 and result["capacity"]:
        notes.append(f"NOTE: requests queued for an outbound connection ({pending:.0f} on average) by the failing step")
    elif pending is not None and pending > 1:
        notes.append(f"WARNING: on average {pending:.0f} requests waited for an outbound connection; "
                     "latency is bound by the connection pool, not by GC or the runtime")
    if head.get("cpu_pct") and head["cpu_pct"] > 90:
        notes.append(f"NOTE: CPU saturated ({head['cpu_pct']:.0f}% of the limit); CPU caps throughput")
    if not result["capacity"] and head.get("cpu_pct") is not None and head["cpu_pct"] < 40 and head.get("p50_ms", 0) > 60:
        notes.append("WARNING: low CPU but high latency; something outside the SUT (backend, pool, k6) is the limit")
    if gc:
        if gc["full_gcs"]:
            notes.append(f"NOTE: {gc['full_gcs']} Full GC(s) in steady state, worst {gc['full_gc_max_ms']} ms")
        if gc["allocation_stalls"]:
            notes.append(f"WARNING: {gc['allocation_stalls']} ZGC allocation stalls "
                         f"(worst {gc['allocation_stall_max_ms']} ms): the collector cannot keep up")
    if head.get("gc_pause_time_pct", 0) > 10:
        notes.append(f"WARNING: {head['gc_pause_time_pct']:.1f}% of wall time spent in GC pauses")
    for item in series:
        if item["panel"].startswith("Old Gen") and item["legend"].endswith("used"):
            if item["first_third"] and item["last_third"] > 1.5 * item["first_third"] \
                    and item["last_third"] - item["first_third"] > 100 * 1048576:
                notes.append("NOTE: old generation keeps growing during the run; a longer test may hit Full GCs")
    return notes


COLUMNS = [
    ("req_per_sec", "req/s", 0), ("p50_ms", "p50 ms", 1), ("p95_ms", "p95 ms", 1), ("p99_ms", "p99 ms", 1),
    ("service_p95_ms", "service p95", 1), ("service_p99_ms", "service p99", 1), ("error_pct", "errors %", 2), ("cpu_pct", "CPU %", 0), ("alloc_mb_s", "alloc MB/s", 0),
    ("promoted_mb_s", "promoted MB/s", 2), ("heap_max_mb", "heap max MB", 0),
    ("container_mb", "container MB", 0), ("gc_pause_avg_ms", "GC avg ms", 2),
    ("gc_pause_max_ms", "GC max ms", 1), ("gc_pause_time_pct", "GC time %", 2), ("full_gcs", "full GCs", 0),
]
COMPARED = [("req_per_sec", "req/s"), ("p50_ms", "p50"), ("p95_ms", "p95"), ("p99_ms", "p99"),
            ("service_p95_ms", "service p95"), ("service_p99_ms", "service p99"), ("promoted_mb_s", "promotion"),
            ("cpu_pct", "CPU"), ("gc_pause_time_pct", "GC time")]


def fmt(value, digits=2):
    return "-" if value is None else f"{value:,.{digits}f}"


def fmt_unit(value, unit):
    if unit in ("bytes", "Bps"):
        return f"{value / 1048576:,.1f} MB" + ("/s" if unit == "Bps" else "")
    if unit == "percentunit":
        return f"{100 * value:.1f}%"
    return f"{value:,.2f}"


def capacity_table(results):
    lines = ["## Capacity", "",
             "Highest request rate each service sustained: at least 97% of it done, under 1% failed, p95 within the goal.",
             "CPU, memory and GC cover the steps up to the first failing one.", "",
             "| scenario | sustained req/s | p95 there, ms | next rate failed because | CPU % | container MB |",
             "|---|---|---|---|---|---|"]
    for sid, result in results.items():
        steps = result["capacity"]["steps"]
        best = next((s for s in steps if s["rate"] == result["capacity"]["max_rate"]), None)
        failed = next((s for s in steps if s["problems"]), None)
        why = f"{failed['rate']:,}: {'; '.join(failed['problems'])}" if failed else "never failed"
        lines.append(f"| {sid} | {result['capacity']['max_rate']:,} | {fmt(best and best['latency_ms']['p95'], 1)} | {why} | "
                     f"{fmt(result['headline'].get('cpu_pct'), 0)} | {fmt(result['headline'].get('container_mb'), 0)} |")
    return lines + [""]


def markdown(run_name, results):
    capacity = {sid: r for sid, r in results.items() if r.get("capacity")}
    steady = {sid: r for sid, r in results.items() if sid not in capacity}
    lines = [
        f"# Benchmark run `{run_name}`",
        "",
        "Client-side numbers (req/s, latency, errors) come from k6 and cover the whole test.",
        "Server-side numbers come from the Grafana dashboard queries and the GC log, steady state only.",
        "Service p95/p99 come from the services' own timers; trust them over k6 if the Docker clock was corrected.",
        "They are estimated from histogram buckets, which differ between Go and Java.",
        "`-` means not measured. k6 is a closed loop (fixed VUs), so throughput and latency move together.",
        "`container MB` is the real memory of the whole container; use it to compare Go with Java.",
        "",
    ]
    if capacity:
        lines += capacity_table(capacity)
    if steady:
        lines += [
            "## Comparison",
            "",
            "| scenario | " + " | ".join(label for _, label, _ in COLUMNS) + " |",
            "|---" * (len(COLUMNS) + 1) + "|",
        ]
    for sid, result in steady.items():
        invalid = any(n.startswith("INVALID") for n in result["findings"])
        cells = [fmt(result["headline"].get(key), digits) for key, _, digits in COLUMNS]
        lines.append(f"| {sid}{' (INVALID)' if invalid else ''} | " + " | ".join(cells) + " |")

    deltas = []
    for sid, result in steady.items():
        base = steady.get(result["meta"].get("compare_to"))
        if not base:
            continue
        parts = []
        for key, label in COMPARED:
            new, old = result["headline"].get(key), base["headline"].get(key)
            if new is not None and old:
                parts.append(f"{label} {100 * (new - old) / old:+.1f}%")
        if parts:
            flag = " (not reliable: one side is INVALID)" if any(
                n.startswith("INVALID") for n in result["findings"] + base["findings"]) else ""
            deltas.append(f"- **{sid}** vs {result['meta']['compare_to']}: {', '.join(parts)}{flag}")
    if deltas:
        lines += ["", "## Changes against baseline", "",
                  "Differences under about 5% are probably noise; each scenario ran once.", ""] + deltas

    lines += ["", "## Automatic findings", ""]
    for sid, result in results.items():
        lines += [f"- **{sid}**: {note}" for note in result["findings"]]
    if not any(r["findings"] for r in results.values()):
        lines.append("None.")

    lines += ["", "## Per scenario detail"]
    for sid, result in results.items():
        meta = result["meta"]
        lines += ["", f"### {sid}", ""]
        lines.append(f"- service: `{meta.get('service', '?')}`, pool size: {meta.get('pool_size', '?')}, "
                     f"path: `{meta.get('path', '/api/data')}`, VUs: {meta.get('vus', '?')}, sustain: {meta.get('sustain', '?')}")
        if meta.get("java_opts"):
            lines.append(f"- JAVA_OPTS: `{meta['java_opts']}`")
        if meta.get("env"):
            lines.append(f"- env: `{meta['env']}`")
        if result.get("capacity"):
            lines += ["", "| offered req/s | done req/s | p50 ms | p95 ms | p99 ms | failed % | problems |", "|---" * 7 + "|"]
            for step in result["capacity"]["steps"]:
                ms = step["latency_ms"]
                lines.append(f"| {step['rate']:,} | {step['achieved']:,.0f} | {ms['p50']:,.1f} | {ms['p95']:,.1f} | "
                             f"{ms['p99']:,.1f} | {100 * step['failed_rate']:.2f} | {'; '.join(step['problems']) or 'none'} |")
            lines.append("")
        if result["gc_log"]:
            lines.append("- GC log: " + ", ".join(f"{k}={v}" for k, v in result["gc_log"].items() if v is not None))
        if result["series"]:
            lines += ["", "| dashboard panel | series | avg | p95 | max | first third | last third |",
                      "|---|---|---|---|---|---|---|"]
            for item in result["series"]:
                cells = [fmt_unit(item[k], item["unit"])
                         for k in ("avg", "p95", "max", "first_third", "last_third")]
                legend = item["legend"].replace("|", "/")
                lines.append(f"| {item['panel']} | {legend} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def analyze_run(run_dir):
    run_dir = Path(run_dir)
    manifest = load_json(run_dir / "manifest.json") or {}
    ids = manifest.get("scenarios") or sorted(p.parent.name for p in run_dir.glob("*/meta.json"))
    results = {sid: analyze_scenario(run_dir / sid) for sid in ids if (run_dir / sid).is_dir()}
    if not results:
        raise SystemExit(f"No scenario folders in {run_dir}")
    (run_dir / "report.md").write_text(markdown(run_dir.name, results), encoding="utf-8")
    compact = {sid: {k: r[k] for k in ("meta", "headline", "gc_log", "capacity", "helper_cpu", "findings")} for sid, r in results.items()}
    (run_dir / "report.json").write_text(json.dumps(compact, indent=2), encoding="utf-8")
    return run_dir / "report.md"


def latest_run(results_dir=common.RESULTS):
    runs = [p.parent for p in Path(results_dir).glob("*/manifest.json")]
    if not runs:
        raise SystemExit(f"No runs found in {results_dir}. Run: python bench/run.py")
    return max(runs, key=lambda p: (p / "manifest.json").stat().st_mtime)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run_dir", nargs="?", help="run folder (default: latest)")
    args = parser.parse_args()
    print(f"Report written to {analyze_run(args.run_dir or latest_run())}")
