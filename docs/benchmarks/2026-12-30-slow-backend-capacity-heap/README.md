# Slow backend, capacity and small heaps

Run `20261230-185123`, 2026-12-30, code at commit `e8c7ce6`. Twenty scenarios, one run each.
**This is a frozen snapshot. Do not edit it; add new runs in their own folder.**
The fast-backend baseline is in [2026-12-29-fast-backend-20ms](../2026-12-29-fast-backend-20ms/README.md).

> **Correction, 2026-12-30.** A browser was opened on the host at 21:28:19, during the ramp-up of
> `heap-reactive-zgc-1024m`. The service's p99 rose from 625 to 1,067 ms within about 20 seconds and was back to 625 ms
> 30 seconds later. The worse p99 of that scenario (852 vs 640 ms) is therefore probably not caused by the smaller heap,
> and "already with a worse p99" under [Small heaps](#small-heaps) should be ignored until the scenario is repeated.
> The browser stayed open for the other four heap scenarios, using little CPU. Those services struggled for the whole
> test, so their results stand. The data and the text below are unchanged.

## Result

1. **The production tuning does what it was designed to do on the blocking service.** With 400-600 ms requests it
   removed the Full GCs (3 to 0), cut promotion to old gen by 97% and halved container memory (1,834 to 925 MB).
2. **Users would not notice at that load.** Throughput and latency are tied across all seven slow scenarios.
3. **The tuned service broke at a lower rate than the default one (1,500 vs 2,000 req/s). This is not confirmed.**
   See [The tuned capacity result](#the-tuned-capacity-result).
4. **Go carried more load than reactive with ZGC on the slow backend** (2,000 vs 1,200 req/s) with much less memory.
   On the fast backend they are close (4,250 vs 4,000).
5. **With a small heap, ParallelGC beats ZGC on reactive.** At 256 MB it did 836 req/s against 531.

## Slow backend at equal load

600 users, `/api/aggregate`: three backend calls in sequence, 400-600 ms in total, 900 ms outbound timeout.
About 0.5% of requests fail on purpose, because the mock holds them for 2 s.

| scenario | req/s | p95 ms | p99 ms | CPU % | container MB | promoted MB/s | longest pause ms | time in GC pauses % | Full GCs |
|---|---|---|---|---|---|---|---|---|---|
| blocking-parallelgc-default | 915 | 601 | 648 | 52 | 1,834 | 6.83 | 93 | 3.23 | 3 |
| blocking-parallelgc-tuned | 914 | 600 | 641 | 51 | 925 | 0.17 | 23 | 2.59 | 0 |
| blocking-zgc | 911 | 600 | 644 | 58 | 1,890 | 0.98 | 0.2 | 0.01 | 0 |
| reactive-parallelgc-default | 910 | 600 | 641 | 59 | 1,313 | 1.16 | 66 | 2.51 | 0 |
| reactive-parallelgc-tuned | 908 | 600 | 641 | 58 | 1,086 | 0.62 | 83 | 2.32 | 0 |
| reactive-zgc | 908 | 599 | 640 | 65 | 1,775 | 1.28 | 0.2 | 0.00 | 0 |
| golang | 905 | 600 | 647 | 52 | 172 | - | - | - | - |

- **The baseline's hypothesis holds.** Requests now outlive a young GC, so their objects need survivor space. In the
  default blocking run adaptive sizing kept survivors near 49 MB with about 43 MB in use, so live data spilled into old
  gen, which filled every 2-3 minutes and caused a Full GC (93, 72 and 66 ms). The tuned 108 MB survivors had room.
- **Why nobody notices:** three pauses under 100 ms in 8 minutes touch too few of 570,000 requests to move p99.
- **The tuning helps reactive much less.** Reactive allocates about half as much per request (572 vs 1,034 KB).
  Promotion fell 46% and memory 17%, and the longest pause was no shorter. Neither reactive ParallelGC run had a
  Full GC, but old gen was still growing in both, so a longer run could.
- **ZGC trades CPU for pauses:** no pause above 0.3 ms, for about 6 points more CPU than default ParallelGC.

## Capacity

The request rate rises in 45 s steps. A step passes if at least 97% of it is done, under 1% fails, and p95 stays
within 100 ms (fast) or 900 ms (slow).

| scenario | highest rate passed | p95 there, ms | first rate failed | service CPU there (max 200%) | container MB |
|---|---|---|---|---|---|
| fast, blocking, ParallelGC default | 4,750 | 73 | 5,000 (p95 102 ms) | 205 | 780 |
| fast, golang | 4,250 | 51 | 4,500 (p95 358 ms) | 188 | 74 |
| fast, reactive, ZGC | 4,000 | 70 | 4,250 (p95 249 ms) | 194 | 1,755 |
| fast, reactive, ParallelGC default | 3,750 | 22 | 4,000 (p95 609 ms) | 174 | 746 |
| slow, golang | 2,000 | 722 | 2,200 (p95 1,135 ms) | 203 | 517 |
| slow, blocking, ParallelGC default | 1,800 | 653 | 2,000 (p95 1,306 ms) | 200 | 1,956 |
| slow, blocking, ParallelGC tuned | 1,400 | 595 | 1,500 (p95 1,753 ms) | 171 | 1,201 |
| slow, reactive, ZGC | 1,200 | 613 | 1,300 (p95 2,252 ms) | 194 | 1,923 |

- **CPU is the limit.** Services fail when they get close to their 2 CPUs. The two that failed on average below that
  (slow blocking tuned, fast reactive ParallelGC) are the least certain results.
- **Fast backend: a narrow field.** All four fall between 3,750 and 4,750 req/s, so the order needs repeat runs.
- **Slow backend: Go is the cheapest per request.** At 1,200 req/s Go and blocking used about 118% CPU and reactive
  with ZGC 165%. At 1,800 Go used 152% and blocking 189%.
- **Reactive degrades hardest once overloaded.** On the slow backend it dropped to 780-1,070 req/s and stayed there.
  It accepts everything (about 1,600 calls in flight), while the blocking service stops at its 1,200 worker threads.
  A concurrency limit would probably help reactive; this was not tested.

### The tuned capacity result

| offered req/s | default: done, CPU, time in GC | tuned: done, CPU, time in GC |
|---|---|---|
| 1,200 | 1,200, 118%, 4.1% | 1,199, 123%, 3.2% |
| 1,400 | 1,399, 136%, 4.6% | 1,399, 138%, 4.0% |
| 1,500 | 1,499, 145%, 5.5% | 1,441, 171%, 9.0% |
| 1,600 | 1,596, 167%, 6.2% | 1,572, 203%, 12.1% |
| 1,800 | 1,791, 189%, 8.1% | 1,596, 206%, 13.3% |
| 2,000 | 1,829, 200%, 13.1% | 1,562, 205%, 15.7% |
| 2,200 | 1,889, 201%, 14.9% | 1,595, 206%, 14.4% |

- **Up to 1,400 the two are equal**, and tuned spends less time in GC.
- **Tuned then tipped over suddenly**, about 25 s into the 1,500 step. Young pauses jumped from about 20 to 90 ms, all
  1,200 workers filled up, and it never recovered. CPU was only near 150% just before. There was no Full GC. The
  trigger is unknown: nothing in the Windows logs explains it, and a chance disturbance is possible.
- **Once both were overloaded, tuned did about 15% less work.** Its survivors were nearly full (about 98 of 108 MB)
  and young pauses averaged 42-50 ms, against about 31 ms for the default. Copying more live data in every young GC
  is a plausible reason, but this run does not prove it.

**Do not conclude that the tuning lowers capacity until both scenarios have been repeated.**

## Small heaps

Reactive, same load as the slow-backend table. The 1,536 MB rows and Go are repeated from there.

| collector and heap | req/s | p95 ms | p99 ms | CPU % | container MB | GC trouble |
|---|---|---|---|---|---|---|
| ZGC 1,536 MB | 908 | 599 | 640 | 65 | 1,775 | none |
| ZGC 1,024 MB | 895 | 607 | 852 | 68 | 1,250 | none |
| ZGC 512 MB | 776 | 875 | 1,060 | 96 | 747 | 11,739 allocation stalls, worst 248 ms |
| ZGC 256 MB | 531 | 1,356 | 1,594 | 87 | 505 | 22,610 allocation stalls, worst 389 ms |
| ParallelGC 1,536 MB | 910 | 600 | 641 | 59 | 1,313 | none |
| ParallelGC 512 MB | 865 | 643 | 742 | 69 | 668 | 453 Full GCs, 14.8% of time in pauses |
| ParallelGC 256 MB | 836 | 674 | 769 | 78 | 427 | 1,250 Full GCs, 26.1% of time in pauses |
| Go | 905 | 600 | 647 | 52 | 172 | none |

- **ZGC needs spare memory.** It works while requests keep allocating, and stalls them when the heap runs out.
  1,024 MB is about its floor here, already with a worse p99.
- **ParallelGC degrades gently.** At 256 MB it spends a quarter of its time paused and still does 92% of the load.
- **Go needs no such trade.** It did the full load in 172 MB. The smallest Java container used 427 MB and lost 8%.

## Go against reactive with ZGC

| | Go | reactive, ZGC |
|---|---|---|
| Slow backend, equal load: CPU / container memory | 52% / 172 MB | 65% / 1,775 MB |
| Slow backend, highest rate | 2,000 req/s | 1,200 req/s |
| Fast backend, highest rate | 4,250 req/s | 4,000 req/s |

At equal load latency is the same. The gap is in memory, and in how much slow traffic fits in 2 CPUs. Java's memory
figure reflects the 1.5 GB heap it was given; ZGC held on with 1,024 MB.

## Limits of this run

- **One run per scenario.** Differences under about 5% are noise. A capacity limit is only as precise as its step
  size, and a single disturbance can move it by several steps.
- **Service-side p95 and p99 are not useful at equal load.** They are estimated from histogram buckets and come out at
  614 and 625 ms for every Java scenario. The p95 and p99 here come from k6, which now uses a steady clock.
- **k6 ran at 88-94% of its CPU limit** in the slow and most heap scenarios. It still sent the full expected load.
- **The mock backend had room on average:** at most about 53% of its limit at equal load, and 41-47% in the slow capacity
  tests. There it runs two single-threaded processes, so an uneven split between them cannot be ruled out.
- The tuned flags were not capacity-tested on the fast backend, nor on reactive.
- p99, promotion and pause figures cover steady load. In the capacity table, container MB covers the steps up to the
  first failure.

## Still open

1. Repeat the slow capacity test for blocking default and tuned, at least three times each, alternating the order.
2. Repeat the fast capacity test, where the services are close together.
3. Test reactive with a concurrency limit.

## Environment

Docker 27.2.0 on Windows (WSL2, 12 CPUs, 15.6 GB for Docker), OpenJDK 24.0.2, k6 2.4.0, mock backend on Node 20.20.2.
Services: 2 CPUs, 2 GB, 1,536 MB Java heap unless stated. Pools, worker threads and tool sizes per scenario are in
`scenarios/<id>/meta.json`.

## Files

- `report.md`, `report.json`: generated report. `manifest.json`: load settings.
- `scenarios/<id>/`: exact settings (`meta.json`) and k6 results.
- `raw-results.tar.gz`: everything, including GC logs and Prometheus series. To rebuild the report, extract it into
  `results/` and run `python bench/analyze.py results/20261230-185123`.
