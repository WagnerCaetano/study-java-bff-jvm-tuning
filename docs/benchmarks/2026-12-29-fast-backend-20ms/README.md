# Baseline: fast backend (20 ms), 200 users

Run `20261229-194819`, 2026-12-29. Seven scenarios, 10 minutes each, one run per scenario.
**This is a frozen snapshot. Do not edit it; add new runs in their own folder.**

## Result

**With a 20 ms backend, the GC choice makes no measurable difference.** All seven scenarios are tied on
throughput and median latency, with zero failed requests. The production tuning neither helps nor hurts
in a way this run can prove.

The test could not have shown a throughput difference. Each of the 200 users waits for its answer, then
pauses 50 ms on average, which caps the test near 2,400 req/s. Every scenario reached 99-100% of that cap
at about half of its CPU limit. This run compares cost at equal load, not maximum capacity.

| scenario | req/s | p50 ms | p95 ms | p99 ms, service timer | CPU % | alloc KB/request | GC pause avg / max ms | time in GC pauses % |
|---|---|---|---|---|---|---|---|---|
| blocking-parallelgc-default | 2,388 | 21.0 | 24.0 | 25.4 | 53 | 304 | 2.42 / 8.7 | 0.34 |
| blocking-parallelgc-tuned | 2,347 | 21.0 | 26.9 | 26.3 | 54 | 305 | 2.62 / 13.9 | 0.42 |
| blocking-zgc | 2,380 | 20.9 | 22.8 | 23.9 | 55 | 333 | 0.03 / 0.3 | 0.01 |
| reactive-parallelgc-default | 2,371 | 21.0 | 22.9 | 23.5 | 52 | 156 | 2.13 / 45.2 | 0.15 |
| reactive-parallelgc-tuned | 2,360 | 21.0 | 23.8 | 24.9 | 54 | 155 | 2.10 / 8.5 | 0.17 |
| reactive-zgc | 2,368 | 21.0 | 22.9 | 23.5 | 57 | 187 | 0.03 / 0.2 | 0.00 |
| golang | 2,359 | 21.0 | 25.0 | 25.9 (*) | 54 | 234 | 0.04 / not measured | not measured |

req/s, p50 and p95 come from k6. The other columns cover the 8 minutes of steady load.
(*) Go uses different histogram buckets, so its service-side p99 is not comparable with the Java ones.

## What the data shows

- **Tuned vs default ParallelGC: no proven difference.** k6 shows p95 12% higher for blocking-tuned, but the
  service's own p95 differs by only 1% (22.2 vs 22.5 ms).
- **Tuned collects slightly more often** (blocking: 1.6 vs 1.4 young GCs per second). Adaptive sizing shrank
  the survivor spaces to about 1 MB and gave the room to Eden. The tuned flags keep 108 MB survivors that
  this workload does not need.

  | ParallelGC, end of run | Eden | each survivor | old gen used |
  |---|---|---|---|
  | blocking default | 510 MB | 1 MB | 70 MB |
  | blocking tuned | 434 MB | 108 MB | 56 MB |
  | reactive default | 509 MB | 1.5 MB | 25 MB |
  | reactive tuned | 434 MB | 108 MB | 18 MB |

- **Objects die young.** Promotion to old gen stays under 0.1 MB/s with ParallelGC, against 360-710 MB/s
  allocated. No scenario had a Full GC in steady state.
- **ZGC nearly removes pauses**, but pauses were already below 0.5% of the time, so users barely notice. It used
  2-5 points more CPU and up to 1.4 GB of heap.
- **Reactive allocates about half as much per request as blocking** (156 vs 304 KB) and runs with 14 threads
  instead of about 170. This is the clearest difference between the Java services.
- **Go used about 12 MB of heap at most**, collecting about 113 times per second.
- **The connection pool was never the limit**: about 55 of 200 connections in use, none queued.

## Limits of this run

- One run per scenario. Differences under about 5% are noise.
- The Docker clock was corrected by about 0.8 s every 30 s, touching roughly 0.2% of requests. k6's p99 and
  maximum latency are therefore unreliable; use the service timer for p99. This also explains k6 maximums
  around 1 s. Time inside Docker ran about 3% slow, so all latencies read slightly low, equally for everyone.
- The host was also playing video.
- The single 45 ms pause in reactive-parallelgc-default happened once; one run cannot say whether it repeats.

## Hypothesis for the next run

Production requests take 400-600 ms with a 900 ms timeout. Young GCs happen about every 0.7 s here, so most of
those requests would be alive during a collection. Their objects would not fit in 1 MB survivors and could spill
into old gen, while the tuned 108 MB survivors could hold them. **If that is right, tuned will show lower
promotion and fewer or shorter major GCs than default.** Adaptive sizing may also grow the survivors on its own,
which would weaken the effect.

## Environment

Docker 27.2.0 on Windows (WSL2, 12 CPUs, 15.6 GB for Docker), OpenJDK 24.0.2, k6 2.4.0, mock backend on Node 20.20.2.
Service limits: 2 CPUs, 2 GB. Mock backend: 1 CPU, ~47 KB JSON after 20 ms. Outbound pool: 200.

## Files

- `report.md`, `report.json`: generated report. `manifest.json`: load settings.
- `scenarios/<id>/`: exact settings (`meta.json`) and k6 results.
- `raw-results.tar.gz`: everything, including GC logs and Prometheus series. To rebuild the report, extract it into
  `results/` and run `python bench/analyze.py results/20261229-194819`.
