"""Offline tests: no Docker, no network. Run: python -m unittest discover bench/tests"""

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
import urllib.parse
from pathlib import Path
from unittest import mock

BENCH = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BENCH))
import analyze  # noqa: E402
import common  # noqa: E402
import run  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


def k6_summary(total=1000, ok=1000, rps=100.0, p95=50.0):
    return {
        "test_run": {"timestamp": "2026-01-01T00:10:00.000Z", "test_duration_sec": 600},
        "requests": {"total": total, "rate_per_sec": rps},
        "status_codes": {"2xx": ok, "4xx": 0, "5xx": total - ok},
        "latency_ms": {"p50": 25.0, "p95": p95, "p99": 80.0, "max": 120.0},
        "errors": {"error_rate": (total - ok) / total},
    }


class FakeDocker(run.Docker):
    """Stands in for Docker: k6 'writes' its summary, everything else succeeds."""

    def __init__(self, folder, k6_exit=0):
        super().__init__(dry_run=False)
        self.folder, self.k6_exit, self.calls = folder, k6_exit, []

    def run(self, args, env=None, check=True, capture=False):
        self.calls.append((args, env))
        out = ""
        if "k6" in args:
            (self.folder / "k6-summary.json").write_text(json.dumps(k6_summary()), encoding="utf-8")
            return subprocess.CompletedProcess(args, self.k6_exit, "", "")
        if args[:2] == ["docker", "inspect"]:
            out = "healthy" if "Health" in args[3] else "false 0"
        return subprocess.CompletedProcess(args, 0, out, "")


def fake_prometheus(url):
    query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    start = float(query["start"][0])
    values = [[start + 5 * i, "0.5"] for i in range(121)]
    values[0][1] = "NaN"
    return json.dumps({"data": {"result": [{"metric": {"id": "PS Old Gen", "gc": "PS"}, "values": values}]}}).encode()


class RegistryTest(unittest.TestCase):
    def test_registry_matches_compose_and_prometheus(self):
        registry = common.load_registry()
        compose = (common.ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        prometheus = (common.ROOT / "prometheus" / "prometheus.yml").read_text(encoding="utf-8")
        for scenario in registry["scenarios"]:
            self.assertIn(f"  {scenario['service']}:", compose)
            self.assertIn(f"job_name: '{scenario['service']}'", prometheus)
            for key in scenario.get("env", {}):
                self.assertIn("${" + key, compose, f"{key} is not passed through by docker-compose.yml")

    def test_selection(self):
        scenarios = common.load_registry()["scenarios"]
        ids = [s["id"] for s in run.select(scenarios)]
        self.assertEqual(7, len(ids))
        self.assertEqual(["reactive-smallpool"], [s["id"] for s in run.select(scenarios, ["reactive-small*"])])
        self.assertNotIn("golang", [s["id"] for s in run.select(scenarios, skip=["golang"])])
        with self.assertRaises(SystemExit):
            run.select(scenarios, ["typo"])

    def test_dashboard_queries_are_bound_to_application(self):
        queries = common.dashboard_queries("bff-golang")
        self.assertFalse([q for q in queries if "$" in q["expr"]])
        self.assertTrue([q for q in queries if "go_memstats_alloc_bytes_total" in q["expr"]])

    def test_slow_profile_is_separate_from_the_baseline(self):
        registry = common.load_registry()
        by_id = {s["id"]: run.plan(registry, s, "run", registry["defaults"]) for s in registry["scenarios"]}
        fast, slow = by_id["blocking-parallelgc-tuned"], by_id["slow-blocking-parallelgc-tuned"]
        self.assertEqual((200, "/api/data", 200), tuple(fast["meta"][k] for k in ("vus", "path", "pool_size")))
        self.assertNotIn("OUTBOUND_TIMEOUT_MS", fast["env"])
        self.assertEqual((600, "/api/aggregate", 1000), tuple(slow["meta"][k] for k in ("vus", "path", "pool_size")))
        self.assertEqual("900", slow["env"]["OUTBOUND_TIMEOUT_MS"])
        self.assertIn("TARGET_PATH=/api/aggregate", slow["k6"])

    def test_clock_skew(self):
        self.assertAlmostEqual(38.5, run.clock_skew("1970-01-01T00:01:38.500000123Z", 60.0), places=3)

    def test_durations(self):
        self.assertEqual(90, run.seconds("1m30s"))
        with self.assertRaises(ValueError):
            run.seconds("10")


    def test_baseline_settings_still_match_the_committed_snapshot(self):
        registry = common.load_registry()
        snapshot = common.ROOT / "docs" / "benchmarks" / "2026-12-29-fast-backend-20ms" / "scenarios"
        for scenario in run.select(registry["scenarios"]):
            old = json.loads((snapshot / scenario["id"] / "meta.json").read_text(encoding="utf-8"))
            new = run.plan(registry, scenario, "20261229-194819", registry["defaults"])["meta"]
            for key in ("service", "java_opts", "env", "pool_size", "vus", "ramp_sec", "sustain"):
                self.assertEqual(old[key], new[key], f"{scenario['id']}: {key} changed")

    def test_heap_and_capacity_settings(self):
        registry = common.load_registry()
        by_id = {s["id"]: run.plan(registry, s, "run", registry["defaults"]) for s in registry["scenarios"]}
        self.assertIn("-Xms256m -Xmx256m", by_id["heap-reactive-zgc-256m"]["meta"]["java_opts"])
        spec = by_id["capacity-fast-golang"]
        self.assertIn("/k6/capacity-test.js", spec["k6"])
        self.assertIn("RATES=2500,3000,3500,3750,4000,4250,4500,4750,5000", spec["k6"])
        self.assertEqual((4.0, 2.0), (spec["meta"]["k6_cpus"], spec["meta"]["mock_cpus"]))

    def test_docker_stats(self):
        line = json.dumps({"Name": "proj-k6-run-ab12", "CPUPerc": "73.5%", "MemUsage": "1.5GiB / 3GiB"})
        self.assertEqual({"name": "k6", "cpu_pct": 73.5, "mem_mb": 1536.0}, run.parse_stats(line, "bff-golang"))
        other = json.dumps({"Name": "grafana", "CPUPerc": "1%", "MemUsage": "45.7MiB / 512MiB"})
        self.assertIsNone(run.parse_stats(other, "bff-golang"))


class GcLogTest(unittest.TestCase):
    def test_parallel_log(self):
        stats = analyze.parse_gc_logs([FIXTURES / "parallel-gc.log"])
        self.assertGreater(stats["pauses"], 5)
        self.assertEqual(1, stats["full_gcs"])
        self.assertEqual(1, stats["heap_after_last_full_gc_mb"])

    def test_zgc_log(self):
        stats = analyze.parse_gc_logs([FIXTURES / "zgc-gc.log"])
        self.assertGreater(stats["pauses"], 3)
        self.assertGreater(stats["zgc_major_cycles"], 0)
        self.assertLess(stats["pause_max_ms"], 5)  # concurrent cycle times must not count as pauses

    def test_window_excludes_everything_outside(self):
        self.assertIsNone(analyze.parse_gc_logs([FIXTURES / "parallel-gc.log"], window=(0, 1)))


class PipelineTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.run_dir = Path(temp.name) / "run"
        self.registry = common.load_registry()

    def execute(self, sid, k6_exit=0):
        scenario = next(s for s in self.registry["scenarios"] if s["id"] == sid)
        spec = run.plan(self.registry, scenario, "run", self.registry["defaults"])
        folder = self.run_dir / sid
        docker = FakeDocker(folder, k6_exit)
        with mock.patch.object(run, "http_get", fake_prometheus), mock.patch.object(run.time, "sleep"), \
                contextlib.redirect_stdout(io.StringIO()):
            run.run_scenario(docker, spec, folder)
        return docker, json.loads((folder / "meta.json").read_text(encoding="utf-8"))

    def test_run_then_analyze(self):
        docker, meta = self.execute("blocking-parallelgc-default")
        self.assertEqual("ok", meta["status"])
        up = next(env for args, env in docker.calls if "up" in args)
        self.assertIn("/results/run/blocking-parallelgc-default/gc.log", up["SUT_JAVA_OPTS"])
        self.assertEqual("200", up["OUTBOUND_POOL_SIZE"])
        self.execute("blocking-zgc", k6_exit=99)  # crossed thresholds are still a valid run

        report = analyze.analyze_run(self.run_dir).read_text(encoding="utf-8")
        self.assertIn("blocking-zgc** vs blocking-parallelgc-default", report)
        self.assertNotIn("INVALID", report)
        data = json.loads((self.run_dir / "report.json").read_text(encoding="utf-8"))
        self.assertEqual(50.0, data["blocking-zgc"]["headline"]["cpu_pct"])

    def test_failed_k6_is_marked_invalid(self):
        _, meta = self.execute("golang", k6_exit=1)
        self.assertEqual("failed", meta["status"])
        self.assertIsNone(meta["java_opts"])
        self.assertIn("golang (INVALID)", analyze.analyze_run(self.run_dir).read_text(encoding="utf-8"))

    def test_errors_invalidate_a_scenario(self):
        folder = self.run_dir / "bad"
        folder.mkdir(parents=True)
        (folder / "meta.json").write_text('{"id": "bad", "status": "ok"}', encoding="utf-8")
        (folder / "k6-summary.json").write_text(json.dumps(k6_summary(ok=300)), encoding="utf-8")
        self.assertTrue(analyze.analyze_scenario(folder)["findings"][0].startswith("INVALID: 70.0%"))

    def test_capacity_report(self):
        def step(rate, achieved, p95=30.0, failed=0.0):
            return {"rate": rate, "achieved": achieved, "failed_rate": failed,
                    "latency_ms": {"p50": 21.0, "p95": p95, "p99": p95}}

        folder = self.run_dir / "cap"
        folder.mkdir(parents=True)
        meta = {"id": "cap", "service": "bff-golang", "start": 1000, "end": 1165, "warmup_sec": 30, "step_sec": 45,
                "k6_cpus": 4.0, "mock_cpus": 2.0,
                "capacity": {"rates": [1000, 2000, 3000], "slo_p95_ms": 100}}
        # the last step recovers by luck: only rates before the first failure count
        summary = k6_summary(ok=500) | {"steps": [step(1000, 999), step(2000, 1500, p95=400.0), step(3000, 3000)]}
        samples = [{"time": 1100, "name": "bff-golang", "cpu_pct": 190, "mem_mb": 60},
                   {"time": 1100, "name": "k6", "cpu_pct": 390, "mem_mb": 900},
                   {"time": 1160, "name": "bff-golang", "cpu_pct": 200, "mem_mb": 999}]
        for name, data in (("meta", meta), ("k6-summary", summary), ("resources", samples)):
            (folder / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")
        result = analyze.analyze_scenario(folder)
        self.assertEqual((1000, 2000), (result["capacity"]["max_rate"], result["capacity"]["first_failing_rate"]))
        self.assertEqual(60, result["headline"]["container_mb"])
        self.assertIn("3,000 req/s passed after a lower rate failed", " ".join(result["findings"]))
        self.assertIn("k6 used 98% of its CPU limit", " ".join(result["findings"]))
        self.assertNotIn("INVALID", " ".join(result["findings"]))
        self.assertIn("| cap | 1,000 | 30.0 | 2,000: only 1,500 req/s done; p95 400 ms over the 100 ms goal |",
                      analyze.markdown("run", {"cap": result}))

    def test_negative_latency_invalidates_a_scenario(self):
        folder = self.run_dir / "jump"
        folder.mkdir(parents=True)
        summary = k6_summary()
        summary["latency_ms"]["min"] = -37000.0
        (folder / "k6-summary.json").write_text(json.dumps(summary), encoding="utf-8")
        self.assertIn("INVALID: negative latencies", " ".join(analyze.analyze_scenario(folder)["findings"]))
        summary["latency_ms"]["min"] = -140.0  # a small correction touches too few requests to matter
        (folder / "k6-summary.json").write_text(json.dumps(summary), encoding="utf-8")
        findings = " ".join(analyze.analyze_scenario(folder)["findings"])
        self.assertIn("small clock corrections", findings)
        self.assertNotIn("INVALID", findings)


if __name__ == "__main__":
    unittest.main()
