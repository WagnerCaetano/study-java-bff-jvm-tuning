---
name: analyze-bench
description: Analyze a BFF benchmark run (latency, throughput, GC, memory, connection pool) and explain which scenario wins and why. Use when asked about benchmark results, GC tuning impact, or to compare scenarios.
---

# Analyze a benchmark run

1. Refresh the report: `python bench/analyze.py` (latest run) or `python bench/analyze.py results/<run>`.
   It needs no Docker.
2. Read `results/<run>/report.md`. It holds the Grafana dashboard's metrics, already aggregated.
3. Answer in this order:
   - **Validity first.** List scenarios marked `INVALID` or with a `WARNING` and say what they rule out.
     Never rank an invalid scenario.
   - **Verdict:** which scenario is best for latency, for throughput and for resource use, with numbers.
   - **Why:** tie each difference to evidence (GC pause time, Full GCs, promotion rate, allocation rate,
     CPU, pool pending). Say "not explained by the data" when it isn't.
   - **Next experiment:** at most three concrete entries to add to `bench/scenarios.json`.
   For `capacity-*` runs, compare the sustained rate, and check the k6 and mock-backend CPU warnings before
   crediting a limit to the service. For `heap-*` runs, an `INVALID` caused by failed requests is the finding
   itself: that heap is too small for the load. Compare Go and Java memory with `container MB`, not heap.
4. Each scenario ran once. Treat differences under about 5% as noise.

Raw data, only if the report is not enough: `results/<run>/<scenario>/` has `metrics.json` (time series),
`gc.log*`, `k6-summary.json`, `meta.json` and `container.log`. Do not load whole GC logs; search them.
