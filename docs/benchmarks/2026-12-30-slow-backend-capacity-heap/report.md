# Benchmark run `20261230-185123`

Client-side numbers (req/s, latency, errors) come from k6 and cover the whole test.
Server-side numbers come from the Grafana dashboard queries and the GC log, steady state only.
Service p95/p99 come from the services' own timers; trust them over k6 if the Docker clock was corrected.
They are estimated from histogram buckets, which differ between Go and Java.
`-` means not measured. k6 is a closed loop (fixed VUs), so throughput and latency move together.
`container MB` is the real memory of the whole container; use it to compare Go with Java.

## Capacity

Highest request rate each service sustained: at least 97% of it done, under 1% failed, p95 within the goal.
CPU, memory and GC cover the steps up to the first failing one.

| scenario | sustained req/s | p95 there, ms | next rate failed because | CPU % | container MB |
|---|---|---|---|---|---|
| capacity-fast-blocking-parallelgc-default | 4,750 | 73.0 | 5,000: p95 102 ms over the 100 ms goal | 74 | 780 |
| capacity-fast-reactive-parallelgc-default | 3,750 | 22.5 | 4,000: only 3,697 req/s done; p95 609 ms over the 100 ms goal | 70 | 746 |
| capacity-fast-reactive-zgc | 4,000 | 70.3 | 4,250: p95 249 ms over the 100 ms goal | 75 | 1,755 |
| capacity-fast-golang | 4,250 | 51.2 | 4,500: p95 358 ms over the 100 ms goal | 72 | 74 |
| capacity-slow-blocking-parallelgc-default | 1,800 | 652.8 | 2,000: only 1,829 req/s done; p95 1,306 ms over the 900 ms goal | 62 | 1,956 |
| capacity-slow-blocking-parallelgc-tuned | 1,400 | 595.2 | 1,500: only 1,441 req/s done; p95 1,753 ms over the 900 ms goal | 54 | 1,201 |
| capacity-slow-reactive-zgc | 1,200 | 613.4 | 1,300: only 1,064 req/s done; p95 2,252 ms over the 900 ms goal | 65 | 1,923 |
| capacity-slow-golang | 2,000 | 721.5 | 2,200: only 2,087 req/s done; p95 1,135 ms over the 900 ms goal | 61 | 517 |

## Comparison

| scenario | req/s | p50 ms | p95 ms | p99 ms | service p95 | service p99 | errors % | CPU % | alloc MB/s | promoted MB/s | heap max MB | container MB | GC avg ms | GC max ms | GC time % | full GCs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| slow-blocking-parallelgc-default | 915 | 509.7 | 600.7 | 647.6 | 614.3 | 625.1 | 0.50 | 52 | 924 | 6.83 | 1,386 | 1,834 | 14.34 | 93.1 | 3.23 | 3 |
| slow-blocking-parallelgc-tuned | 914 | 509.0 | 599.6 | 640.6 | 614.3 | 625.1 | 0.52 | 51 | 921 | 0.17 | 577 | 925 | 12.10 | 22.7 | 2.59 | 0 |
| slow-blocking-zgc | 911 | 508.9 | 599.7 | 644.3 | 614.2 | 625.0 | 0.51 | 58 | 1,068 | 0.98 | 1,462 | 1,890 | 0.03 | 0.2 | 0.01 | 0 |
| slow-reactive-parallelgc-default | 910 | 509.1 | 599.8 | 640.6 | 614.3 | 625.1 | 0.50 | 59 | 508 | 1.16 | 1,050 | 1,313 | 18.61 | 66.1 | 2.51 | 0 |
| slow-reactive-parallelgc-tuned | 908 | 509.0 | 599.7 | 641.0 | 614.3 | 625.1 | 0.50 | 58 | 509 | 0.62 | 814 | 1,086 | 19.72 | 83.1 | 2.32 | 0 |
| slow-reactive-zgc | 908 | 508.3 | 599.1 | 639.7 | 614.2 | 625.1 | 0.51 | 65 | 606 | 1.28 | 1,380 | 1,775 | 0.03 | 0.2 | 0.00 | 0 |
| slow-golang | 905 | 509.2 | 600.2 | 646.7 | 594.3 | 669.2 | 0.50 | 52 | 886 | - | 144 | 172 | 0.06 | - | - | - |
| heap-reactive-zgc-1024m | 895 | 511.4 | 607.0 | 851.7 | 626.7 | 659.3 | 0.51 | 68 | 628 | 1.92 | 896 | 1,250 | 0.03 | 0.5 | 0.01 | 0 |
| heap-reactive-zgc-512m | 776 | 594.9 | 874.8 | 1,059.8 | 811.6 | 956.7 | 0.50 | 96 | 719 | 215.72 | 512 | 747 | 0.02 | 0.7 | 0.06 | 0 |
| heap-reactive-zgc-256m | 531 | 884.3 | 1,356.3 | 1,594.0 | 1,261.9 | 1,467.0 | 0.59 | 87 | 547 | 266.79 | 256 | 505 | 0.02 | 1.2 | 0.06 | 0 |
| heap-reactive-parallelgc-512m | 865 | 527.7 | 642.9 | 742.4 | 625.2 | 704.2 | 0.52 | 69 | 480 | 186.03 | 440 | 668 | 23.91 | 190.5 | 14.77 | 453 |
| heap-reactive-parallelgc-256m | 836 | 548.2 | 674.3 | 768.9 | 671.6 | 717.7 | 0.50 | 78 | 464 | 174.43 | 203 | 427 | 16.20 | 158.7 | 26.11 | 1,250 |

## Changes against baseline

Differences under about 5% are probably noise; each scenario ran once.

- **slow-blocking-parallelgc-tuned** vs slow-blocking-parallelgc-default: req/s -0.1%, p50 -0.2%, p95 -0.2%, p99 -1.1%, service p95 -0.0%, service p99 -0.0%, promotion -97.5%, CPU -1.9%, GC time -19.6%
- **slow-blocking-zgc** vs slow-blocking-parallelgc-default: req/s -0.4%, p50 -0.2%, p95 -0.2%, p99 -0.5%, service p95 -0.0%, service p99 -0.0%, promotion -85.7%, CPU +11.7%, GC time -99.7%
- **slow-reactive-parallelgc-default** vs slow-blocking-parallelgc-default: req/s -0.5%, p50 -0.1%, p95 -0.2%, p99 -1.1%, service p95 +0.0%, service p99 +0.0%, promotion -83.0%, CPU +13.1%, GC time -22.3%
- **slow-reactive-parallelgc-tuned** vs slow-reactive-parallelgc-default: req/s -0.3%, p50 -0.0%, p95 -0.0%, p99 +0.1%, service p95 -0.0%, service p99 -0.0%, promotion -46.3%, CPU -1.2%, GC time -7.3%
- **slow-reactive-zgc** vs slow-reactive-parallelgc-default: req/s -0.2%, p50 -0.2%, p95 -0.1%, p99 -0.1%, service p95 -0.0%, service p99 +0.0%, promotion +10.5%, CPU +9.5%, GC time -99.8%
- **slow-golang** vs slow-blocking-parallelgc-default: req/s -1.1%, p50 -0.1%, p95 -0.1%, p99 -0.1%, service p95 -3.3%, service p99 +7.1%, CPU -0.1%
- **heap-reactive-zgc-1024m** vs slow-reactive-zgc: req/s -1.5%, p50 +0.6%, p95 +1.3%, p99 +33.1%, service p95 +2.0%, service p99 +5.5%, promotion +50.1%, CPU +5.5%, GC time +65.5%
- **heap-reactive-zgc-512m** vs slow-reactive-zgc: req/s -14.6%, p50 +17.0%, p95 +46.0%, p99 +65.7%, service p95 +32.1%, service p99 +53.0%, promotion +16717.8%, CPU +47.4%, GC time +1067.1%
- **heap-reactive-zgc-256m** vs slow-reactive-zgc: req/s -41.5%, p50 +74.0%, p95 +126.4%, p99 +149.2%, service p95 +105.5%, service p99 +134.7%, promotion +20699.0%, CPU +34.8%, GC time +1206.0%
- **heap-reactive-parallelgc-512m** vs slow-reactive-parallelgc-default: req/s -5.0%, p50 +3.6%, p95 +7.2%, p99 +15.9%, service p95 +1.8%, service p99 +12.7%, promotion +15927.7%, CPU +16.8%, GC time +489.4%
- **heap-reactive-parallelgc-256m** vs slow-reactive-parallelgc-default: req/s -8.2%, p50 +7.7%, p95 +12.4%, p99 +20.0%, service p95 +9.3%, service p99 +14.8%, promotion +14927.9%, CPU +31.2%, GC time +942.0%

## Automatic findings

- **slow-blocking-parallelgc-default**: WARNING: k6 used 91% of its CPU limit; it may be the bottleneck instead of the service
- **slow-blocking-parallelgc-default**: NOTE: 3 Full GC(s) in steady state, worst 93.135 ms
- **slow-blocking-parallelgc-tuned**: WARNING: k6 used 89% of its CPU limit; it may be the bottleneck instead of the service
- **slow-blocking-zgc**: WARNING: k6 used 93% of its CPU limit; it may be the bottleneck instead of the service
- **slow-reactive-parallelgc-default**: WARNING: k6 used 88% of its CPU limit; it may be the bottleneck instead of the service
- **slow-reactive-parallelgc-default**: NOTE: old generation keeps growing during the run; a longer test may hit Full GCs
- **slow-reactive-parallelgc-tuned**: WARNING: k6 used 88% of its CPU limit; it may be the bottleneck instead of the service
- **slow-reactive-parallelgc-tuned**: NOTE: old generation keeps growing during the run; a longer test may hit Full GCs
- **slow-reactive-zgc**: WARNING: k6 used 94% of its CPU limit; it may be the bottleneck instead of the service
- **slow-golang**: WARNING: k6 used 90% of its CPU limit; it may be the bottleneck instead of the service
- **capacity-fast-reactive-parallelgc-default**: NOTE: requests queued for an outbound connection (22 on average) by the failing step
- **capacity-fast-reactive-zgc**: NOTE: requests queued for an outbound connection (4 on average) by the failing step
- **capacity-slow-blocking-parallelgc-default**: NOTE: 21 Full GC(s) in steady state, worst 142.203 ms
- **capacity-slow-blocking-parallelgc-default**: NOTE: old generation keeps growing during the run; a longer test may hit Full GCs
- **heap-reactive-zgc-1024m**: WARNING: k6 used 94% of its CPU limit; it may be the bottleneck instead of the service
- **heap-reactive-zgc-512m**: NOTE: CPU saturated (96% of the limit); CPU caps throughput
- **heap-reactive-zgc-512m**: WARNING: 11739 ZGC allocation stalls (worst 247.81 ms): the collector cannot keep up
- **heap-reactive-zgc-256m**: WARNING: 22610 ZGC allocation stalls (worst 389.44 ms): the collector cannot keep up
- **heap-reactive-parallelgc-512m**: WARNING: k6 used 92% of its CPU limit; it may be the bottleneck instead of the service
- **heap-reactive-parallelgc-512m**: NOTE: 453 Full GC(s) in steady state, worst 190.537 ms
- **heap-reactive-parallelgc-512m**: WARNING: 14.8% of wall time spent in GC pauses
- **heap-reactive-parallelgc-256m**: WARNING: k6 used 92% of its CPU limit; it may be the bottleneck instead of the service
- **heap-reactive-parallelgc-256m**: NOTE: 1250 Full GC(s) in steady state, worst 158.712 ms
- **heap-reactive-parallelgc-256m**: WARNING: 26.1% of wall time spent in GC pauses

## Per scenario detail

### slow-blocking-parallelgc-default

- service: `bff-blocking`, pool size: 1000, path: `/api/aggregate`, VUs: 600, sustain: 8m
- JAVA_OPTS: `-XX:+UseParallelGC -Xms1536m -Xmx1536m -Xlog:gc*:file=/results/20261230-185123/slow-blocking-parallelgc-default/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- env: `{'OUTBOUND_TIMEOUT_MS': '900', 'HTTP_WORKERS': '700'}`
- GC log: pauses=1139, pause_total_ms=16328.12, pause_avg_ms=14.335, pause_p99_ms=24.123, pause_max_ms=93.135, full_gcs=3, full_gc_max_ms=93.135, heap_after_last_full_gc_mb=132, zgc_major_cycles=0, zgc_minor_cycles=0, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 504.28 | 505.65 | 506.47 | 504.38 | 504.41 |
| HTTP Request Latency (percentiles) | p90 | 600.85 | 601.42 | 601.66 | 600.90 | 600.83 |
| HTTP Request Latency (percentiles) | p95 | 614.30 | 614.65 | 614.89 | 614.34 | 614.30 |
| HTTP Request Latency (percentiles) | p99 | 625.06 | 625.37 | 625.57 | 625.09 | 625.07 |
| HTTP Requests/sec (throughput) | req/s | 1,006.95 | 1,060.92 | 1,063.84 | 999.17 | 1,008.30 |
| Process CPU Usage | CPU | 52.3% | 54.4% | 63.9% | 53.1% | 51.9% |
| JVM Heap Memory Used by Pool | PS Eden Space | 199.1 MB | 375.6 MB | 395.4 MB | 214.5 MB | 186.1 MB |
| JVM Heap Memory Used by Pool | PS Old Gen | 552.4 MB | 956.4 MB | 1,011.4 MB | 503.5 MB | 611.2 MB |
| JVM Heap Memory Used by Pool | PS Survivor Space | 42.8 MB | 47.5 MB | 48.1 MB | 43.4 MB | 43.0 MB |
| JVM Non-Heap Memory | Metaspace | 42.1 MB | 42.3 MB | 42.3 MB | 42.0 MB | 42.3 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.4 MB | 4.4 MB | 4.4 MB | 4.4 MB | 4.4 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 12.0 MB | 14.9 MB | 15.0 MB | 14.6 MB | 9.2 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 5.4 MB | 5.7 MB | 5.7 MB | 5.6 MB | 5.2 MB |
| GC Avg Pause Duration (ms/event) | PS MarkSweep avg pause | 68.50 | 72.00 | 72.00 | 72.00 | 65.00 |
| GC Avg Pause Duration (ms/event) | PS Scavenge avg pause | 13.77 | 15.96 | 16.61 | 14.57 | 13.40 |
| GC Count Rate (events/sec) | PS MarkSweep | 0.00 | 0.04 | 0.04 | 0.00 | 0.01 |
| GC Count Rate (events/sec) | PS Scavenge | 2.23 | 2.36 | 2.36 | 2.21 | 2.24 |
| Allocation Rate (Eden) | Allocated/s | 924.4 MB/s | 976.8 MB/s | 979.8 MB/s | 917.2 MB/s | 925.5 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 6.8 MB/s | 7.3 MB/s | 7.6 MB/s | 6.5 MB/s | 7.0 MB/s |
| Eden Space (Used vs Max) | PS Eden Space used | 199.1 MB | 375.6 MB | 395.4 MB | 214.5 MB | 186.1 MB |
| Eden Space (Used vs Max) | Eden max | 414.6 MB | 418.5 MB | 425.5 MB | 415.4 MB | 414.0 MB |
| Survivor Space (Used vs Max) | PS Survivor Space used | 42.8 MB | 47.5 MB | 48.1 MB | 43.4 MB | 43.0 MB |
| Survivor Space (Used vs Max) | Survivor max | 48.5 MB | 51.0 MB | 53.0 MB | 48.1 MB | 48.7 MB |
| Old Gen (Used vs Max) | PS Old Gen used | 552.4 MB | 956.4 MB | 1,011.4 MB | 503.5 MB | 611.2 MB |
| Old Gen (Used vs Max) | Old Gen max | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB |
| Thread Count | Live threads | 596.97 | 599.00 | 599.00 | 594.15 | 598.70 |
| Thread Count | Daemon threads | 6.00 | 6.00 | 6.00 | 6.00 | 6.00 |
| Total Heap Used vs Max | Heap used | 794.4 MB | 1,256.4 MB | 1,385.6 MB | 761.3 MB | 840.4 MB |
| Total Heap Used vs Max | Heap max | 1,487.1 MB | 1,489.0 MB | 1,489.5 MB | 1,487.5 MB | 1,486.6 MB |
| Active Outbound Connections | Active connections | 533.57 | 561.00 | 572.00 | 536.82 | 528.42 |
| Idle Outbound Connections | Idle connections | 32.73 | 79.00 | 164.00 | 29.18 | 38.15 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Connection Pool Summary | Max | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 |
| Pool Utilization (%) | Pool utilization | 53.4% | 56.1% | 57.2% | 53.7% | 52.8% |

### slow-blocking-parallelgc-tuned

- service: `bff-blocking`, pool size: 1000, path: `/api/aggregate`, VUs: 600, sustain: 8m
- JAVA_OPTS: `-XX:+UseParallelGC -XX:MaxGCPauseMillis=200 -XX:GCTimeRatio=9 -XX:SurvivorRatio=4 -XX:ParallelGCThreads=2 -XX:NewSize=650m -XX:MaxNewSize=750m -XX:-UseAdaptiveSizePolicy -XX:MaxHeapFreeRatio=100 -Xms1536m -Xmx1536m -Xlog:gc*:file=/results/20261230-185123/slow-blocking-parallelgc-tuned/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- env: `{'OUTBOUND_TIMEOUT_MS': '900', 'HTTP_WORKERS': '700'}`
- GC log: pauses=1089, pause_total_ms=13180.38, pause_avg_ms=12.103, pause_p99_ms=18.629, pause_max_ms=22.72, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=0, zgc_minor_cycles=0, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 504.19 | 505.14 | 505.49 | 504.01 | 504.25 |
| HTTP Request Latency (percentiles) | p90 | 600.77 | 601.15 | 601.28 | 600.74 | 600.82 |
| HTTP Request Latency (percentiles) | p95 | 614.26 | 614.50 | 614.54 | 614.25 | 614.27 |
| HTTP Request Latency (percentiles) | p99 | 625.05 | 625.21 | 625.29 | 625.06 | 625.04 |
| HTTP Requests/sec (throughput) | req/s | 1,003.59 | 1,061.44 | 1,063.96 | 988.58 | 1,012.36 |
| Process CPU Usage | CPU | 51.4% | 52.5% | 62.4% | 51.3% | 51.4% |
| JVM Heap Memory Used by Pool | PS Eden Space | 214.7 MB | 424.7 MB | 433.9 MB | 224.6 MB | 208.1 MB |
| JVM Heap Memory Used by Pool | PS Old Gen | 77.8 MB | 113.5 MB | 117.1 MB | 51.5 MB | 104.1 MB |
| JVM Heap Memory Used by Pool | PS Survivor Space | 47.3 MB | 52.0 MB | 54.0 MB | 47.7 MB | 47.0 MB |
| JVM Non-Heap Memory | Metaspace | 42.1 MB | 42.3 MB | 42.3 MB | 42.0 MB | 42.3 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.4 MB | 4.4 MB | 4.4 MB | 4.4 MB | 4.4 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 15.5 MB | 16.1 MB | 16.1 MB | 14.8 MB | 16.0 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 5.9 MB | 6.2 MB | 6.3 MB | 5.6 MB | 6.2 MB |
| GC Avg Pause Duration (ms/event) | PS Scavenge avg pause | 11.75 | 12.18 | 12.30 | 11.59 | 11.91 |
| GC Count Rate (events/sec) | PS MarkSweep | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| GC Count Rate (events/sec) | PS Scavenge | 2.12 | 2.25 | 2.28 | 2.09 | 2.14 |
| Allocation Rate (Eden) | Allocated/s | 920.7 MB/s | 976.5 MB/s | 989.5 MB/s | 907.3 MB/s | 928.7 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 0.2 MB/s | 0.3 MB/s | 0.5 MB/s | 0.2 MB/s | 0.2 MB/s |
| Eden Space (Used vs Max) | PS Eden Space used | 214.7 MB | 424.7 MB | 433.9 MB | 224.6 MB | 208.1 MB |
| Eden Space (Used vs Max) | Eden max | 434.0 MB | 434.0 MB | 434.0 MB | 434.0 MB | 434.0 MB |
| Survivor Space (Used vs Max) | PS Survivor Space used | 47.3 MB | 52.0 MB | 54.0 MB | 47.7 MB | 47.0 MB |
| Survivor Space (Used vs Max) | Survivor max | 108.0 MB | 108.0 MB | 108.0 MB | 108.0 MB | 108.0 MB |
| Old Gen (Used vs Max) | PS Old Gen used | 77.8 MB | 113.5 MB | 117.1 MB | 51.5 MB | 104.1 MB |
| Old Gen (Used vs Max) | Old Gen max | 886.0 MB | 886.0 MB | 886.0 MB | 886.0 MB | 886.0 MB |
| Thread Count | Live threads | 591.42 | 593.00 | 596.00 | 589.18 | 593.09 |
| Thread Count | Daemon threads | 6.00 | 6.00 | 6.00 | 6.00 | 6.00 |
| Total Heap Used vs Max | Heap used | 339.8 MB | 542.8 MB | 577.1 MB | 323.8 MB | 359.2 MB |
| Total Heap Used vs Max | Heap max | 1,428.0 MB | 1,428.0 MB | 1,428.0 MB | 1,428.0 MB | 1,428.0 MB |
| Active Outbound Connections | Active connections | 536.76 | 559.00 | 569.00 | 533.32 | 535.71 |
| Idle Outbound Connections | Idle connections | 28.49 | 51.00 | 90.00 | 30.59 | 30.38 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Connection Pool Summary | Max | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 |
| Pool Utilization (%) | Pool utilization | 53.7% | 55.9% | 56.9% | 53.3% | 53.6% |

### slow-blocking-zgc

- service: `bff-blocking`, pool size: 1000, path: `/api/aggregate`, VUs: 600, sustain: 8m
- JAVA_OPTS: `-XX:+UseZGC -Xms1536m -Xmx1536m -Xlog:gc*:file=/results/20261230-185123/slow-blocking-zgc/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- env: `{'OUTBOUND_TIMEOUT_MS': '900', 'HTTP_WORKERS': '700'}`
- GC log: pauses=1437, pause_total_ms=41.43, pause_avg_ms=0.029, pause_p99_ms=0.063, pause_max_ms=0.212, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=39, zgc_minor_cycles=414, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 503.57 | 504.68 | 505.13 | 502.90 | 504.12 |
| HTTP Request Latency (percentiles) | p90 | 600.56 | 601.08 | 601.34 | 600.32 | 600.79 |
| HTTP Request Latency (percentiles) | p95 | 614.16 | 614.45 | 614.62 | 614.04 | 614.29 |
| HTTP Request Latency (percentiles) | p99 | 625.04 | 625.25 | 625.34 | 625.02 | 625.09 |
| HTTP Requests/sec (throughput) | req/s | 999.02 | 1,062.40 | 1,065.08 | 987.81 | 1,000.53 |
| Process CPU Usage | CPU | 58.5% | 61.0% | 64.3% | 58.6% | 58.3% |
| JVM Heap Memory Used by Pool | ZGC Old Generation | 69.5 MB | 80.0 MB | 86.0 MB | 68.7 MB | 72.0 MB |
| JVM Heap Memory Used by Pool | ZGC Young Generation | 757.8 MB | 1,302.0 MB | 1,380.0 MB | 761.3 MB | 765.4 MB |
| JVM Non-Heap Memory | Metaspace | 42.2 MB | 42.3 MB | 42.3 MB | 42.0 MB | 42.3 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.4 MB | 4.4 MB | 4.4 MB | 4.4 MB | 4.4 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 10.8 MB | 11.0 MB | 11.1 MB | 10.5 MB | 11.0 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 6.3 MB | 6.6 MB | 6.6 MB | 6.1 MB | 6.5 MB |
| GC Avg Pause Duration (ms/event) | ZGC Major Pauses avg pause | 0.01 | 0.09 | 0.20 | 0.01 | 0.02 |
| GC Avg Pause Duration (ms/event) | ZGC Minor Pauses avg pause | 0.01 | 0.03 | 0.04 | 0.02 | 0.01 |
| GC Count Rate (events/sec) | ZGC Major Pauses | 0.39 | 0.57 | 0.57 | 0.43 | 0.34 |
| GC Count Rate (events/sec) | ZGC Minor Pauses | 2.41 | 2.64 | 2.76 | 2.39 | 2.43 |
| Allocation Rate (Eden) | Allocated/s | 1,068.3 MB/s | 1,147.7 MB/s | 1,172.0 MB/s | 1,059.1 MB/s | 1,067.5 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 1.0 MB/s | 1.6 MB/s | 2.1 MB/s | 1.1 MB/s | 0.9 MB/s |
| Eden Space (Used vs Max) | ZGC Young Generation used | 757.8 MB | 1,302.0 MB | 1,380.0 MB | 761.3 MB | 765.4 MB |
| Eden Space (Used vs Max) | Eden max | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB |
| Old Gen (Used vs Max) | ZGC Old Generation used | 69.5 MB | 80.0 MB | 86.0 MB | 68.7 MB | 72.0 MB |
| Old Gen (Used vs Max) | Old Gen max | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB |
| Thread Count | Live threads | 591.68 | 597.00 | 597.00 | 587.59 | 595.44 |
| Thread Count | Daemon threads | 6.00 | 6.00 | 6.00 | 6.00 | 6.00 |
| Total Heap Used vs Max | Heap used | 827.3 MB | 1,366.0 MB | 1,462.0 MB | 830.0 MB | 837.4 MB |
| Total Heap Used vs Max | Heap max | 3,072.0 MB | 3,072.0 MB | 3,072.0 MB | 3,072.0 MB | 3,072.0 MB |
| Active Outbound Connections | Active connections | 530.79 | 560.00 | 571.00 | 527.65 | 535.68 |
| Idle Outbound Connections | Idle connections | 35.12 | 78.00 | 210.00 | 35.12 | 32.15 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Connection Pool Summary | Max | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 |
| Pool Utilization (%) | Pool utilization | 53.1% | 56.0% | 57.1% | 52.8% | 53.6% |

### slow-reactive-parallelgc-default

- service: `bff-reactive`, pool size: 1000, path: `/api/aggregate`, VUs: 600, sustain: 8m
- JAVA_OPTS: `-XX:+UseParallelGC -Xms1536m -Xmx1536m -Xlog:gc*:file=/results/20261230-185123/slow-reactive-parallelgc-default/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- env: `{'OUTBOUND_TIMEOUT_MS': '900', 'HTTP_WORKERS': '700'}`
- GC log: pauses=688, pause_total_ms=12800.01, pause_avg_ms=18.605, pause_p99_ms=33.713, pause_max_ms=66.075, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=0, zgc_minor_cycles=0, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 504.33 | 505.52 | 506.00 | 504.52 | 504.34 |
| HTTP Request Latency (percentiles) | p90 | 600.89 | 601.48 | 601.87 | 601.00 | 600.92 |
| HTTP Request Latency (percentiles) | p95 | 614.33 | 614.79 | 615.07 | 614.46 | 614.30 |
| HTTP Request Latency (percentiles) | p99 | 625.08 | 625.47 | 625.65 | 625.22 | 624.99 |
| HTTP Requests/sec (throughput) | req/s | 1,000.62 | 1,062.48 | 1,065.20 | 995.84 | 1,002.11 |
| Process CPU Usage | CPU | 59.2% | 60.8% | 62.6% | 59.5% | 58.9% |
| JVM Heap Memory Used by Pool | PS Eden Space | 202.4 MB | 357.8 MB | 381.5 MB | 201.6 MB | 247.8 MB |
| JVM Heap Memory Used by Pool | PS Old Gen | 387.6 MB | 619.6 MB | 637.6 MB | 174.1 MB | 578.5 MB |
| JVM Heap Memory Used by Pool | PS Survivor Space | 56.3 MB | 61.0 MB | 62.5 MB | 56.3 MB | 55.9 MB |
| JVM Non-Heap Memory | Metaspace | 42.9 MB | 43.0 MB | 43.0 MB | 42.7 MB | 43.0 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.6 MB | 4.6 MB | 4.6 MB | 4.6 MB | 4.6 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 16.7 MB | 17.3 MB | 17.3 MB | 15.9 MB | 17.2 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 6.3 MB | 6.6 MB | 6.7 MB | 6.0 MB | 6.5 MB |
| GC Avg Pause Duration (ms/event) | PS Scavenge avg pause | 18.20 | 19.29 | 19.72 | 17.82 | 18.65 |
| GC Count Rate (events/sec) | PS MarkSweep | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| GC Count Rate (events/sec) | PS Scavenge | 1.33 | 1.40 | 1.45 | 1.34 | 1.33 |
| Allocation Rate (Eden) | Allocated/s | 508.3 MB/s | 539.4 MB/s | 552.1 MB/s | 505.7 MB/s | 508.7 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 1.2 MB/s | 3.2 MB/s | 3.5 MB/s | 1.7 MB/s | 0.7 MB/s |
| Eden Space (Used vs Max) | PS Eden Space used | 202.4 MB | 357.8 MB | 381.5 MB | 201.6 MB | 247.8 MB |
| Eden Space (Used vs Max) | Eden max | 382.5 MB | 390.0 MB | 399.5 MB | 380.2 MB | 384.1 MB |
| Survivor Space (Used vs Max) | PS Survivor Space used | 56.3 MB | 61.0 MB | 62.5 MB | 56.3 MB | 55.9 MB |
| Survivor Space (Used vs Max) | Survivor max | 64.7 MB | 72.0 MB | 83.0 MB | 65.9 MB | 63.9 MB |
| Old Gen (Used vs Max) | PS Old Gen used | 387.6 MB | 619.6 MB | 637.6 MB | 174.1 MB | 578.5 MB |
| Old Gen (Used vs Max) | Old Gen max | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB |
| Thread Count | Live threads | 14.00 | 14.00 | 14.00 | 14.00 | 14.00 |
| Thread Count | Daemon threads | 12.00 | 12.00 | 12.00 | 12.00 | 12.00 |
| Total Heap Used vs Max | Heap used | 646.2 MB | 1,019.0 MB | 1,049.6 MB | 432.1 MB | 882.2 MB |
| Total Heap Used vs Max | Heap max | 1,471.2 MB | 1,474.5 MB | 1,476.0 MB | 1,470.2 MB | 1,472.1 MB |
| Active Outbound Connections | Active connections | 536.90 | 559.00 | 569.00 | 536.24 | 538.21 |
| Idle Outbound Connections | Idle connections | 29.09 | 57.00 | 96.00 | 28.76 | 29.53 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.03 | 0.00 | 1.00 | 0.00 | 0.00 |
| Connection Pool Summary | Max | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 |
| Pool Utilization (%) | Pool utilization | 53.7% | 55.9% | 56.9% | 53.6% | 53.8% |

### slow-reactive-parallelgc-tuned

- service: `bff-reactive`, pool size: 1000, path: `/api/aggregate`, VUs: 600, sustain: 8m
- JAVA_OPTS: `-XX:+UseParallelGC -XX:MaxGCPauseMillis=200 -XX:GCTimeRatio=9 -XX:SurvivorRatio=4 -XX:ParallelGCThreads=2 -XX:NewSize=650m -XX:MaxNewSize=750m -XX:-UseAdaptiveSizePolicy -XX:MaxHeapFreeRatio=100 -Xms1536m -Xmx1536m -Xlog:gc*:file=/results/20261230-185123/slow-reactive-parallelgc-tuned/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- env: `{'OUTBOUND_TIMEOUT_MS': '900', 'HTTP_WORKERS': '700'}`
- GC log: pauses=604, pause_total_ms=11910.67, pause_avg_ms=19.72, pause_p99_ms=28.868, pause_max_ms=83.065, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=0, zgc_minor_cycles=0, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 503.99 | 505.03 | 505.85 | 503.55 | 504.04 |
| HTTP Request Latency (percentiles) | p90 | 600.80 | 601.49 | 601.62 | 600.58 | 600.87 |
| HTTP Request Latency (percentiles) | p95 | 614.29 | 614.80 | 614.97 | 614.16 | 614.34 |
| HTTP Request Latency (percentiles) | p99 | 625.08 | 625.49 | 625.76 | 625.02 | 625.12 |
| HTTP Requests/sec (throughput) | req/s | 999.68 | 1,062.44 | 1,066.12 | 988.88 | 1,004.21 |
| Process CPU Usage | CPU | 58.5% | 60.6% | 61.7% | 58.3% | 58.6% |
| JVM Heap Memory Used by Pool | PS Eden Space | 217.7 MB | 408.0 MB | 426.0 MB | 219.0 MB | 209.4 MB |
| JVM Heap Memory Used by Pool | PS Old Gen | 179.3 MB | 324.0 MB | 341.5 MB | 71.1 MB | 288.3 MB |
| JVM Heap Memory Used by Pool | PS Survivor Space | 64.9 MB | 70.1 MB | 70.9 MB | 64.5 MB | 65.4 MB |
| JVM Non-Heap Memory | Metaspace | 42.8 MB | 43.0 MB | 43.0 MB | 42.6 MB | 42.9 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.6 MB | 4.6 MB | 4.6 MB | 4.6 MB | 4.6 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 16.4 MB | 17.1 MB | 17.1 MB | 15.6 MB | 17.0 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 6.3 MB | 6.7 MB | 6.7 MB | 6.0 MB | 6.6 MB |
| GC Avg Pause Duration (ms/event) | PS Scavenge avg pause | 19.27 | 20.40 | 21.68 | 18.70 | 19.68 |
| GC Count Rate (events/sec) | PS MarkSweep | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| GC Count Rate (events/sec) | PS Scavenge | 1.17 | 1.24 | 1.25 | 1.16 | 1.18 |
| Allocation Rate (Eden) | Allocated/s | 508.7 MB/s | 538.2 MB/s | 555.5 MB/s | 503.4 MB/s | 511.1 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 0.6 MB/s | 0.7 MB/s | 0.8 MB/s | 0.6 MB/s | 0.6 MB/s |
| Eden Space (Used vs Max) | PS Eden Space used | 217.7 MB | 408.0 MB | 426.0 MB | 219.0 MB | 209.4 MB |
| Eden Space (Used vs Max) | Eden max | 434.0 MB | 434.0 MB | 434.0 MB | 434.0 MB | 434.0 MB |
| Survivor Space (Used vs Max) | PS Survivor Space used | 64.9 MB | 70.1 MB | 70.9 MB | 64.5 MB | 65.4 MB |
| Survivor Space (Used vs Max) | Survivor max | 108.0 MB | 108.0 MB | 108.0 MB | 108.0 MB | 108.0 MB |
| Old Gen (Used vs Max) | PS Old Gen used | 179.3 MB | 324.0 MB | 341.5 MB | 71.1 MB | 288.3 MB |
| Old Gen (Used vs Max) | Old Gen max | 886.0 MB | 886.0 MB | 886.0 MB | 886.0 MB | 886.0 MB |
| Thread Count | Live threads | 14.00 | 14.00 | 14.00 | 14.00 | 14.00 |
| Thread Count | Daemon threads | 12.00 | 12.00 | 12.00 | 12.00 | 12.00 |
| Total Heap Used vs Max | Heap used | 461.9 MB | 708.0 MB | 813.7 MB | 354.6 MB | 563.0 MB |
| Total Heap Used vs Max | Heap max | 1,428.0 MB | 1,428.0 MB | 1,428.0 MB | 1,428.0 MB | 1,428.0 MB |
| Active Outbound Connections | Active connections | 538.02 | 559.00 | 568.00 | 534.56 | 538.35 |
| Idle Outbound Connections | Idle connections | 28.08 | 64.00 | 91.00 | 29.68 | 29.82 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.03 | 0.00 | 1.00 | 0.03 | 0.03 |
| Connection Pool Summary | Max | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 |
| Pool Utilization (%) | Pool utilization | 53.8% | 55.9% | 56.8% | 53.5% | 53.8% |

### slow-reactive-zgc

- service: `bff-reactive`, pool size: 1000, path: `/api/aggregate`, VUs: 600, sustain: 8m
- JAVA_OPTS: `-XX:+UseZGC -Xms1536m -Xmx1536m -Xlog:gc*:file=/results/20261230-185123/slow-reactive-zgc/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- env: `{'OUTBOUND_TIMEOUT_MS': '900', 'HTTP_WORKERS': '700'}`
- GC log: pauses=870, pause_total_ms=25.17, pause_avg_ms=0.029, pause_p99_ms=0.069, pause_max_ms=0.234, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=33, zgc_minor_cycles=235, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 503.33 | 504.35 | 504.74 | 503.27 | 503.06 |
| HTTP Request Latency (percentiles) | p90 | 600.57 | 601.17 | 601.45 | 600.53 | 600.49 |
| HTTP Request Latency (percentiles) | p95 | 614.19 | 614.63 | 614.72 | 614.14 | 614.17 |
| HTTP Request Latency (percentiles) | p99 | 625.09 | 625.40 | 625.49 | 625.03 | 625.12 |
| HTTP Requests/sec (throughput) | req/s | 996.75 | 1,062.96 | 1,066.56 | 993.55 | 999.32 |
| Process CPU Usage | CPU | 64.8% | 67.4% | 68.5% | 64.9% | 64.6% |
| JVM Heap Memory Used by Pool | ZGC Old Generation | 49.3 MB | 62.0 MB | 68.0 MB | 50.6 MB | 47.6 MB |
| JVM Heap Memory Used by Pool | ZGC Young Generation | 727.3 MB | 1,238.0 MB | 1,330.0 MB | 730.9 MB | 739.5 MB |
| JVM Non-Heap Memory | Metaspace | 42.8 MB | 43.0 MB | 43.0 MB | 42.6 MB | 42.9 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.6 MB | 4.6 MB | 4.6 MB | 4.6 MB | 4.6 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 11.7 MB | 12.0 MB | 12.0 MB | 11.2 MB | 12.0 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 7.0 MB | 7.4 MB | 7.4 MB | 6.7 MB | 7.3 MB |
| GC Avg Pause Duration (ms/event) | ZGC Major Pauses avg pause | 0.02 | 0.20 | 0.40 | 0.02 | 0.05 |
| GC Avg Pause Duration (ms/event) | ZGC Minor Pauses avg pause | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| GC Count Rate (events/sec) | ZGC Major Pauses | 0.32 | 0.46 | 0.46 | 0.28 | 0.36 |
| GC Count Rate (events/sec) | ZGC Minor Pauses | 1.36 | 1.47 | 1.56 | 1.36 | 1.35 |
| Allocation Rate (Eden) | Allocated/s | 606.4 MB/s | 652.1 MB/s | 674.9 MB/s | 606.6 MB/s | 606.2 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 1.3 MB/s | 1.8 MB/s | 2.1 MB/s | 1.4 MB/s | 1.2 MB/s |
| Eden Space (Used vs Max) | ZGC Young Generation used | 727.3 MB | 1,238.0 MB | 1,330.0 MB | 730.9 MB | 739.5 MB |
| Eden Space (Used vs Max) | Eden max | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB |
| Old Gen (Used vs Max) | ZGC Old Generation used | 49.3 MB | 62.0 MB | 68.0 MB | 50.6 MB | 47.6 MB |
| Old Gen (Used vs Max) | Old Gen max | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB |
| Thread Count | Live threads | 14.00 | 14.00 | 14.00 | 14.00 | 14.00 |
| Thread Count | Daemon threads | 12.00 | 12.00 | 12.00 | 12.00 | 12.00 |
| Total Heap Used vs Max | Heap used | 776.7 MB | 1,286.0 MB | 1,380.0 MB | 781.5 MB | 787.1 MB |
| Total Heap Used vs Max | Heap max | 3,072.0 MB | 3,072.0 MB | 3,072.0 MB | 3,072.0 MB | 3,072.0 MB |
| Active Outbound Connections | Active connections | 540.68 | 562.00 | 567.00 | 540.53 | 537.35 |
| Idle Outbound Connections | Idle connections | 24.75 | 59.00 | 76.00 | 25.26 | 28.56 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.01 | 0.00 | 1.00 | 0.03 | 0.00 |
| Connection Pool Summary | Max | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 |
| Pool Utilization (%) | Pool utilization | 54.1% | 56.2% | 56.7% | 54.1% | 53.7% |

### slow-golang

- service: `bff-golang`, pool size: 1000, path: `/api/aggregate`, VUs: 600, sustain: 8m
- env: `{'OUTBOUND_TIMEOUT_MS': '900', 'HTTP_WORKERS': '700'}`

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| Golang Request Latency (percentiles) | p50 | 503.68 | 504.92 | 505.54 | 503.38 | 504.00 |
| Golang Request Latency (percentiles) | p90 | 584.25 | 585.21 | 586.42 | 584.00 | 584.29 |
| Golang Request Latency (percentiles) | p95 | 594.30 | 595.37 | 596.47 | 594.01 | 594.36 |
| Golang Request Latency (percentiles) | p99 | 669.17 | 676.39 | 680.93 | 665.64 | 670.74 |
| Go Throughput | req/s | 987.89 | 1,062.20 | 1,066.04 | 977.11 | 992.02 |
| Go Error Responses | errors/s | 4.94 | 5.69 | 6.12 | 4.79 | 5.01 |
| Go CPU Usage (share of 2 CPUs) | CPU | 52.3% | 56.0% | 59.7% | 51.5% | 52.3% |
| Go Allocation Rate | Allocated/s | 885.8 MB/s | 952.9 MB/s | 956.1 MB/s | 876.3 MB/s | 889.3 MB/s |
| Go Heap | Heap in use | 104.5 MB | 133.9 MB | 143.8 MB | 104.5 MB | 107.9 MB |
| Go Heap | Next GC target | 146.6 MB | 158.1 MB | 161.5 MB | 145.1 MB | 146.5 MB |
| Go GC Avg Pause Duration (ms/event) | avg pause | 0.06 | 0.07 | 0.09 | 0.06 | 0.06 |
| Go GC Count Rate | GC/s | 14.57 | 15.56 | 15.60 | 14.65 | 14.54 |
| Go Goroutines | goroutines | 2,281.09 | 2,318.00 | 2,391.00 | 2,268.35 | 2,288.50 |

### capacity-fast-blocking-parallelgc-default

- service: `bff-blocking`, pool size: 200, path: `/api/data`, VUs: 2000, sustain: ?
- JAVA_OPTS: `-XX:+UseParallelGC -Xms1536m -Xmx1536m -Xlog:gc*:file=/results/20261230-185123/capacity-fast-blocking-parallelgc-default/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- env: `{'MOCK_WORKERS': '2', 'MOCK_CPUS': '2.0', 'K6_CPUS': '4.0', 'K6_MEMORY': '3G'}`

| offered req/s | done req/s | p50 ms | p95 ms | p99 ms | failed % | problems |
|---|---|---|---|---|---|---|
| 2,500 | 2,500 | 20.7 | 21.5 | 21.9 | 0.00 | none |
| 3,000 | 3,000 | 20.7 | 21.6 | 22.3 | 0.00 | none |
| 3,500 | 3,500 | 20.7 | 21.6 | 22.4 | 0.00 | none |
| 3,750 | 3,750 | 20.7 | 21.7 | 22.5 | 0.00 | none |
| 4,000 | 3,990 | 20.8 | 23.4 | 70.3 | 0.00 | none |
| 4,250 | 4,249 | 20.9 | 41.3 | 74.5 | 0.00 | none |
| 4,500 | 4,495 | 21.1 | 55.4 | 77.8 | 0.00 | none |
| 4,750 | 4,742 | 21.3 | 73.0 | 99.3 | 0.00 | none |
| 5,000 | 4,991 | 34.7 | 102.4 | 146.4 | 0.00 | p95 102 ms over the 100 ms goal |

- GC log: pauses=785, pause_total_ms=2594.99, pause_avg_ms=3.306, pause_p99_ms=16.973, pause_max_ms=67.337, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=0, zgc_minor_cycles=0, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 19.86 | 20.73 | 21.55 | 19.58 | 20.35 |
| HTTP Request Latency (percentiles) | p90 | 24.29 | 32.69 | 43.77 | 21.82 | 28.80 |
| HTTP Request Latency (percentiles) | p95 | 28.94 | 55.21 | 58.54 | 22.11 | 40.92 |
| HTTP Request Latency (percentiles) | p99 | 42.84 | 79.81 | 83.53 | 22.33 | 70.57 |
| HTTP Requests/sec (throughput) | req/s | 3,505.00 | 4,548.72 | 4,712.73 | 2,587.21 | 4,298.56 |
| Process CPU Usage | CPU | 74.3% | 99.4% | 100.0% | 53.5% | 94.9% |
| JVM Heap Memory Used by Pool | PS Eden Space | 256.7 MB | 484.8 MB | 502.6 MB | 256.7 MB | 316.2 MB |
| JVM Heap Memory Used by Pool | PS Old Gen | 42.8 MB | 80.8 MB | 82.8 MB | 25.0 MB | 68.7 MB |
| JVM Heap Memory Used by Pool | PS Survivor Space | 1.2 MB | 2.5 MB | 3.5 MB | 0.8 MB | 1.7 MB |
| JVM Non-Heap Memory | Metaspace | 41.9 MB | 42.2 MB | 42.2 MB | 41.7 MB | 42.1 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.4 MB | 4.4 MB | 4.4 MB | 4.4 MB | 4.4 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 14.8 MB | 15.8 MB | 15.9 MB | 13.9 MB | 15.7 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 5.7 MB | 6.0 MB | 6.0 MB | 5.4 MB | 6.0 MB |
| GC Avg Pause Duration (ms/event) | PS Scavenge avg pause | 2.71 | 4.95 | 5.25 | 1.89 | 3.82 |
| GC Count Rate (events/sec) | PS MarkSweep | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| GC Count Rate (events/sec) | PS Scavenge | 1.87 | 2.42 | 2.53 | 1.38 | 2.30 |
| Allocation Rate (Eden) | Allocated/s | 947.8 MB/s | 1,224.6 MB/s | 1,289.1 MB/s | 700.9 MB/s | 1,161.6 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 0.2 MB/s | 0.4 MB/s | 0.5 MB/s | 0.1 MB/s | 0.3 MB/s |
| Eden Space (Used vs Max) | PS Eden Space used | 256.7 MB | 484.8 MB | 502.6 MB | 256.7 MB | 316.2 MB |
| Eden Space (Used vs Max) | Eden max | 507.7 MB | 510.0 MB | 510.0 MB | 508.9 MB | 505.6 MB |
| Survivor Space (Used vs Max) | PS Survivor Space used | 1.2 MB | 2.5 MB | 3.5 MB | 0.8 MB | 1.7 MB |
| Survivor Space (Used vs Max) | Survivor max | 2.2 MB | 4.0 MB | 5.0 MB | 1.6 MB | 3.2 MB |
| Old Gen (Used vs Max) | PS Old Gen used | 42.8 MB | 80.8 MB | 82.8 MB | 25.0 MB | 68.7 MB |
| Old Gen (Used vs Max) | Old Gen max | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB |
| Thread Count | Live threads | 165.69 | 212.00 | 212.00 | 117.52 | 212.00 |
| Thread Count | Daemon threads | 6.00 | 6.00 | 6.00 | 6.00 | 6.00 |
| Total Heap Used vs Max | Heap used | 300.7 MB | 525.5 MB | 585.6 MB | 282.5 MB | 386.6 MB |
| Total Heap Used vs Max | Heap max | 1,533.8 MB | 1,535.0 MB | 1,535.0 MB | 1,534.5 MB | 1,532.8 MB |
| Active Outbound Connections | Active connections | 80.63 | 146.00 | 197.00 | 59.26 | 101.89 |
| Idle Outbound Connections | Idle connections | 52.78 | 123.00 | 158.00 | 17.26 | 98.11 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Connection Pool Summary | Max | 200.00 | 200.00 | 200.00 | 200.00 | 200.00 |
| Pool Utilization (%) | Pool utilization | 40.3% | 73.0% | 98.5% | 29.6% | 50.9% |

### capacity-fast-reactive-parallelgc-default

- service: `bff-reactive`, pool size: 200, path: `/api/data`, VUs: 2000, sustain: ?
- JAVA_OPTS: `-XX:+UseParallelGC -Xms1536m -Xmx1536m -Xlog:gc*:file=/results/20261230-185123/capacity-fast-reactive-parallelgc-default/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- env: `{'MOCK_WORKERS': '2', 'MOCK_CPUS': '2.0', 'K6_CPUS': '4.0', 'K6_MEMORY': '3G'}`

| offered req/s | done req/s | p50 ms | p95 ms | p99 ms | failed % | problems |
|---|---|---|---|---|---|---|
| 2,500 | 2,500 | 20.8 | 21.8 | 23.2 | 0.00 | none |
| 3,000 | 3,000 | 20.9 | 21.9 | 22.9 | 0.00 | none |
| 3,500 | 3,493 | 21.0 | 39.3 | 89.6 | 0.00 | none |
| 3,750 | 3,750 | 21.0 | 22.5 | 26.3 | 0.00 | none |
| 4,000 | 3,697 | 76.8 | 609.3 | 683.3 | 0.00 | only 3,697 req/s done; p95 609 ms over the 100 ms goal |
| 4,250 | 4,175 | 366.8 | 508.1 | 559.4 | 0.00 | p95 508 ms over the 100 ms goal |
| 4,500 | 4,257 | 411.2 | 547.5 | 602.0 | 0.00 | only 4,257 req/s done; p95 548 ms over the 100 ms goal |
| 4,750 | 4,403 | 415.9 | 526.9 | 574.2 | 0.00 | only 4,403 req/s done; p95 527 ms over the 100 ms goal |
| 5,000 | 4,419 | 419.6 | 525.6 | 603.7 | 0.00 | only 4,419 req/s done; p95 526 ms over the 100 ms goal |

- GC log: pauses=192, pause_total_ms=731.35, pause_avg_ms=3.809, pause_p99_ms=67.657, pause_max_ms=68.606, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=0, zgc_minor_cycles=0, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 19.68 | 19.89 | 20.77 | 19.59 | 19.76 |
| HTTP Request Latency (percentiles) | p90 | 26.71 | 22.64 | 231.45 | 21.84 | 36.23 |
| HTTP Request Latency (percentiles) | p95 | 29.52 | 32.21 | 283.55 | 22.12 | 41.31 |
| HTTP Request Latency (percentiles) | p99 | 40.10 | 80.98 | 344.36 | 22.38 | 55.54 |
| HTTP Requests/sec (throughput) | req/s | 3,000.74 | 3,714.94 | 3,822.77 | 2,341.44 | 3,551.65 |
| Process CPU Usage | CPU | 70.1% | 87.9% | 99.1% | 55.6% | 83.4% |
| JVM Heap Memory Used by Pool | PS Eden Space | 255.5 MB | 496.5 MB | 500.9 MB | 203.9 MB | 270.3 MB |
| JVM Heap Memory Used by Pool | PS Old Gen | 25.4 MB | 35.1 MB | 133.3 MB | 17.3 MB | 37.4 MB |
| JVM Heap Memory Used by Pool | PS Survivor Space | 1.7 MB | 2.0 MB | 19.1 MB | 1.0 MB | 2.8 MB |
| JVM Non-Heap Memory | Metaspace | 42.2 MB | 42.5 MB | 42.5 MB | 42.0 MB | 42.4 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.6 MB | 4.6 MB | 4.6 MB | 4.6 MB | 4.6 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 15.2 MB | 15.9 MB | 16.0 MB | 14.7 MB | 15.8 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 6.1 MB | 6.5 MB | 6.6 MB | 5.9 MB | 6.4 MB |
| GC Avg Pause Duration (ms/event) | PS Scavenge avg pause | 2.45 | 3.33 | 11.63 | 2.11 | 2.98 |
| GC Count Rate (events/sec) | PS MarkSweep | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| GC Count Rate (events/sec) | PS Scavenge | 0.82 | 1.01 | 1.04 | 0.65 | 0.97 |
| Allocation Rate (Eden) | Allocated/s | 415.2 MB/s | 511.3 MB/s | 528.3 MB/s | 325.1 MB/s | 491.4 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 0.2 MB/s | 0.5 MB/s | 3.9 MB/s | 0.0 MB/s | 0.3 MB/s |
| Eden Space (Used vs Max) | PS Eden Space used | 255.5 MB | 496.5 MB | 500.9 MB | 203.9 MB | 270.3 MB |
| Eden Space (Used vs Max) | Eden max | 505.1 MB | 509.0 MB | 509.0 MB | 506.7 MB | 501.9 MB |
| Survivor Space (Used vs Max) | PS Survivor Space used | 1.7 MB | 2.0 MB | 19.1 MB | 1.0 MB | 2.8 MB |
| Survivor Space (Used vs Max) | Survivor max | 3.4 MB | 5.0 MB | 41.0 MB | 2.6 MB | 5.1 MB |
| Old Gen (Used vs Max) | PS Old Gen used | 25.4 MB | 35.1 MB | 133.3 MB | 17.3 MB | 37.4 MB |
| Old Gen (Used vs Max) | Old Gen max | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB |
| Thread Count | Live threads | 14.89 | 16.00 | 16.00 | 14.00 | 16.00 |
| Thread Count | Daemon threads | 12.89 | 14.00 | 14.00 | 12.00 | 14.00 |
| Total Heap Used vs Max | Heap used | 282.6 MB | 516.9 MB | 527.2 MB | 222.2 MB | 310.6 MB |
| Total Heap Used vs Max | Heap max | 1,532.5 MB | 1,534.5 MB | 1,534.5 MB | 1,533.4 MB | 1,531.0 MB |
| Active Outbound Connections | Active connections | 76.20 | 195.00 | 200.00 | 54.93 | 103.27 |
| Idle Outbound Connections | Idle connections | 73.51 | 125.00 | 128.00 | 39.13 | 96.67 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 21.60 | 106.00 | 741.00 | 0.00 | 64.80 |
| Connection Pool Summary | Max | 200.00 | 200.00 | 200.00 | 200.00 | 200.00 |
| Pool Utilization (%) | Pool utilization | 38.1% | 97.5% | 100.0% | 27.5% | 51.6% |

### capacity-fast-reactive-zgc

- service: `bff-reactive`, pool size: 200, path: `/api/data`, VUs: 2000, sustain: ?
- JAVA_OPTS: `-XX:+UseZGC -Xms1536m -Xmx1536m -Xlog:gc*:file=/results/20261230-185123/capacity-fast-reactive-zgc/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- env: `{'MOCK_WORKERS': '2', 'MOCK_CPUS': '2.0', 'K6_CPUS': '4.0', 'K6_MEMORY': '3G'}`

| offered req/s | done req/s | p50 ms | p95 ms | p99 ms | failed % | problems |
|---|---|---|---|---|---|---|
| 2,500 | 2,500 | 20.8 | 21.7 | 22.2 | 0.00 | none |
| 3,000 | 3,000 | 20.8 | 21.8 | 22.7 | 0.00 | none |
| 3,500 | 3,500 | 21.0 | 22.2 | 25.6 | 0.00 | none |
| 3,750 | 3,741 | 21.0 | 25.3 | 83.0 | 0.00 | none |
| 4,000 | 3,998 | 21.2 | 70.3 | 112.4 | 0.00 | none |
| 4,250 | 4,195 | 99.0 | 248.6 | 298.5 | 0.00 | p95 249 ms over the 100 ms goal |
| 4,500 | 3,478 | 551.5 | 692.2 | 772.1 | 0.00 | only 3,478 req/s done; p95 692 ms over the 100 ms goal |
| 4,750 | 3,586 | 531.4 | 682.6 | 780.4 | 0.00 | only 3,586 req/s done; p95 683 ms over the 100 ms goal |
| 5,000 | 3,626 | 527.9 | 667.0 | 716.8 | 0.00 | only 3,626 req/s done; p95 667 ms over the 100 ms goal |

- GC log: pauses=440, pause_total_ms=12.21, pause_avg_ms=0.028, pause_p99_ms=0.055, pause_max_ms=0.407, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=34, zgc_minor_cycles=90, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 20.04 | 21.05 | 31.33 | 19.59 | 20.90 |
| HTTP Request Latency (percentiles) | p90 | 29.72 | 89.54 | 119.92 | 21.85 | 45.43 |
| HTTP Request Latency (percentiles) | p95 | 37.06 | 102.90 | 159.84 | 22.13 | 66.88 |
| HTTP Request Latency (percentiles) | p99 | 49.87 | 151.91 | 194.51 | 24.61 | 100.42 |
| HTTP Requests/sec (throughput) | req/s | 3,124.09 | 3,979.32 | 4,161.29 | 2,382.89 | 3,744.06 |
| Process CPU Usage | CPU | 75.1% | 98.9% | 100.0% | 57.3% | 91.7% |
| JVM Heap Memory Used by Pool | ZGC Old Generation | 34.4 MB | 38.0 MB | 38.0 MB | 32.8 MB | 35.4 MB |
| JVM Heap Memory Used by Pool | ZGC Young Generation | 780.4 MB | 1,350.0 MB | 1,382.0 MB | 680.9 MB | 798.6 MB |
| JVM Non-Heap Memory | Metaspace | 42.3 MB | 42.5 MB | 42.6 MB | 42.1 MB | 42.5 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.6 MB | 4.6 MB | 4.6 MB | 4.6 MB | 4.6 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 10.5 MB | 10.9 MB | 11.0 MB | 10.1 MB | 10.8 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 6.5 MB | 6.7 MB | 6.8 MB | 6.4 MB | 6.7 MB |
| GC Avg Pause Duration (ms/event) | ZGC Major Pauses avg pause | 0.01 | 0.08 | 0.17 | 0.00 | 0.03 |
| GC Avg Pause Duration (ms/event) | ZGC Minor Pauses avg pause | 0.02 | 0.10 | 0.26 | 0.04 | 0.01 |
| GC Count Rate (events/sec) | ZGC Major Pauses | 0.62 | 0.94 | 1.05 | 0.69 | 0.48 |
| GC Count Rate (events/sec) | ZGC Minor Pauses | 0.92 | 1.50 | 1.52 | 0.56 | 1.27 |
| Allocation Rate (Eden) | Allocated/s | 514.4 MB/s | 671.1 MB/s | 699.6 MB/s | 392.1 MB/s | 620.7 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 0.3 MB/s | 0.6 MB/s | 1.3 MB/s | 0.4 MB/s | 0.3 MB/s |
| Eden Space (Used vs Max) | ZGC Young Generation used | 780.4 MB | 1,350.0 MB | 1,382.0 MB | 680.9 MB | 798.6 MB |
| Eden Space (Used vs Max) | Eden max | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB |
| Old Gen (Used vs Max) | ZGC Old Generation used | 34.4 MB | 38.0 MB | 38.0 MB | 32.8 MB | 35.4 MB |
| Old Gen (Used vs Max) | Old Gen max | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB |
| Thread Count | Live threads | 15.59 | 16.00 | 16.00 | 14.78 | 16.00 |
| Thread Count | Daemon threads | 13.59 | 14.00 | 14.00 | 12.78 | 14.00 |
| Total Heap Used vs Max | Heap used | 814.8 MB | 1,382.0 MB | 1,416.0 MB | 713.7 MB | 834.0 MB |
| Total Heap Used vs Max | Heap max | 3,072.0 MB | 3,072.0 MB | 3,072.0 MB | 3,072.0 MB | 3,072.0 MB |
| Active Outbound Connections | Active connections | 78.09 | 200.00 | 200.00 | 56.33 | 105.33 |
| Idle Outbound Connections | Idle connections | 94.50 | 139.00 | 140.00 | 61.39 | 94.72 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 4.13 | 5.00 | 205.00 | 0.00 | 12.39 |
| Connection Pool Summary | Max | 200.00 | 200.00 | 200.00 | 200.00 | 200.00 |
| Pool Utilization (%) | Pool utilization | 39.0% | 100.0% | 100.0% | 28.2% | 52.7% |

### capacity-fast-golang

- service: `bff-golang`, pool size: 200, path: `/api/data`, VUs: 2000, sustain: ?
- env: `{'MOCK_WORKERS': '2', 'MOCK_CPUS': '2.0', 'K6_CPUS': '4.0', 'K6_MEMORY': '3G'}`

| offered req/s | done req/s | p50 ms | p95 ms | p99 ms | failed % | problems |
|---|---|---|---|---|---|---|
| 2,500 | 2,500 | 20.8 | 22.1 | 23.7 | 0.00 | none |
| 3,000 | 3,000 | 21.0 | 22.6 | 25.7 | 0.00 | none |
| 3,500 | 3,500 | 21.1 | 24.6 | 64.7 | 0.00 | none |
| 3,750 | 3,750 | 21.3 | 27.1 | 48.6 | 0.00 | none |
| 4,000 | 4,000 | 21.4 | 27.9 | 45.8 | 0.00 | none |
| 4,250 | 4,243 | 21.6 | 51.2 | 103.0 | 0.00 | none |
| 4,500 | 4,400 | 166.0 | 358.5 | 432.0 | 0.00 | p95 358 ms over the 100 ms goal |
| 4,750 | 4,588 | 401.1 | 494.2 | 531.2 | 0.00 | only 4,588 req/s done; p95 494 ms over the 100 ms goal |
| 5,000 | 4,586 | 401.3 | 539.6 | 813.5 | 0.00 | only 4,586 req/s done; p95 540 ms over the 100 ms goal |


| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| Golang Request Latency (percentiles) | p50 | 22.30 | 22.72 | 24.36 | 22.01 | 22.61 |
| Golang Request Latency (percentiles) | p90 | 28.14 | 35.23 | 140.37 | 24.42 | 35.38 |
| Golang Request Latency (percentiles) | p95 | 32.77 | 67.27 | 179.74 | 24.72 | 47.46 |
| Golang Request Latency (percentiles) | p99 | 49.53 | 98.80 | 266.60 | 24.96 | 79.58 |
| Go Throughput | req/s | 3,222.97 | 4,075.88 | 4,405.84 | 2,394.65 | 3,901.45 |
| Go CPU Usage (share of 2 CPUs) | CPU | 72.5% | 86.7% | 93.5% | 57.9% | 82.9% |
| Go Allocation Rate | Allocated/s | 668.4 MB/s | 845.2 MB/s | 914.2 MB/s | 496.6 MB/s | 809.0 MB/s |
| Go Heap | Heap in use | 12.7 MB | 18.3 MB | 36.6 MB | 9.4 MB | 16.1 MB |
| Go Heap | Next GC target | 16.0 MB | 22.4 MB | 41.2 MB | 12.3 MB | 20.3 MB |
| Go GC Avg Pause Duration (ms/event) | avg pause | 0.06 | 0.07 | 0.10 | 0.05 | 0.06 |
| Go GC Count Rate | GC/s | 98.00 | 108.25 | 111.80 | 95.67 | 96.41 |
| Go Goroutines | goroutines | 705.78 | 1,021.00 | 1,623.00 | 530.05 | 907.67 |

### capacity-slow-blocking-parallelgc-default

- service: `bff-blocking`, pool size: 2000, path: `/api/aggregate`, VUs: 2000, sustain: ?
- JAVA_OPTS: `-XX:+UseParallelGC -Xms1536m -Xmx1536m -Xlog:gc*:file=/results/20261230-185123/capacity-slow-blocking-parallelgc-default/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- env: `{'OUTBOUND_TIMEOUT_MS': '900', 'HTTP_WORKERS': '1200', 'MOCK_WORKERS': '2', 'MOCK_CPUS': '2.0', 'K6_CPUS': '4.0', 'K6_MEMORY': '3G'}`

| offered req/s | done req/s | p50 ms | p95 ms | p99 ms | failed % | problems |
|---|---|---|---|---|---|---|
| 600 | 600 | 501.2 | 592.4 | 600.2 | 0.50 | none |
| 800 | 800 | 502.8 | 592.2 | 600.4 | 0.53 | none |
| 1,000 | 1,000 | 502.2 | 592.9 | 601.0 | 0.49 | none |
| 1,200 | 1,200 | 504.5 | 594.6 | 607.5 | 0.48 | none |
| 1,300 | 1,299 | 504.3 | 594.7 | 608.3 | 0.50 | none |
| 1,400 | 1,399 | 505.4 | 595.7 | 611.7 | 0.51 | none |
| 1,500 | 1,499 | 505.8 | 596.0 | 613.9 | 0.49 | none |
| 1,600 | 1,596 | 511.5 | 604.4 | 682.4 | 0.55 | none |
| 1,800 | 1,791 | 527.0 | 652.8 | 758.8 | 0.51 | none |
| 2,000 | 1,829 | 1,030.6 | 1,306.3 | 1,514.4 | 0.49 | only 1,829 req/s done; p95 1,306 ms over the 900 ms goal |
| 2,200 | 1,889 | 1,003.2 | 1,285.7 | 1,512.5 | 0.49 | only 1,889 req/s done; p95 1,286 ms over the 900 ms goal |

- GC log: pauses=1194, pause_total_ms=21934.99, pause_avg_ms=18.371, pause_p99_ms=82.591, pause_max_ms=142.203, full_gcs=21, full_gc_max_ms=142.203, heap_after_last_full_gc_mb=203, zgc_major_cycles=0, zgc_minor_cycles=0, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 505.52 | 521.31 | 547.00 | 501.75 | 511.37 |
| HTTP Request Latency (percentiles) | p90 | 602.78 | 614.62 | 682.34 | 599.66 | 608.14 |
| HTTP Request Latency (percentiles) | p95 | 617.13 | 628.72 | 740.86 | 613.72 | 623.46 |
| HTTP Request Latency (percentiles) | p99 | 641.05 | 712.30 | 975.69 | 624.96 | 673.04 |
| HTTP Requests/sec (throughput) | req/s | 1,135.81 | 1,670.15 | 1,814.92 | 691.33 | 1,522.30 |
| Process CPU Usage | CPU | 61.6% | 94.6% | 100.0% | 36.8% | 85.2% |
| JVM Heap Memory Used by Pool | PS Eden Space | 226.0 MB | 388.2 MB | 423.8 MB | 196.0 MB | 263.3 MB |
| JVM Heap Memory Used by Pool | PS Old Gen | 415.7 MB | 945.1 MB | 1,020.8 MB | 85.8 MB | 554.1 MB |
| JVM Heap Memory Used by Pool | PS Survivor Space | 41.2 MB | 48.3 MB | 53.1 MB | 33.4 MB | 45.5 MB |
| JVM Non-Heap Memory | Metaspace | 42.1 MB | 42.3 MB | 42.3 MB | 41.9 MB | 42.3 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.4 MB | 4.4 MB | 4.4 MB | 4.4 MB | 4.4 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 9.5 MB | 15.4 MB | 15.5 MB | 14.4 MB | 2.5 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 4.6 MB | 5.8 MB | 5.8 MB | 5.3 MB | 3.2 MB |
| GC Avg Pause Duration (ms/event) | PS MarkSweep avg pause | 64.38 | 73.00 | 87.33 | 64.07 | 68.70 |
| GC Avg Pause Duration (ms/event) | PS Scavenge avg pause | 14.09 | 22.38 | 28.61 | 7.80 | 19.21 |
| GC Count Rate (events/sec) | PS MarkSweep | 0.04 | 0.14 | 0.15 | 0.00 | 0.09 |
| GC Count Rate (events/sec) | PS Scavenge | 2.48 | 3.73 | 4.08 | 1.45 | 3.37 |
| Allocation Rate (Eden) | Allocated/s | 1,043.3 MB/s | 1,539.0 MB/s | 1,663.4 MB/s | 636.8 MB/s | 1,396.9 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 35.1 MB/s | 112.2 MB/s | 127.9 MB/s | 1.2 MB/s | 79.7 MB/s |
| Eden Space (Used vs Max) | PS Eden Space used | 226.0 MB | 388.2 MB | 423.8 MB | 196.0 MB | 263.3 MB |
| Eden Space (Used vs Max) | Eden max | 419.2 MB | 454.0 MB | 457.0 MB | 439.2 MB | 403.6 MB |
| Survivor Space (Used vs Max) | PS Survivor Space used | 41.2 MB | 48.3 MB | 53.1 MB | 33.4 MB | 45.5 MB |
| Survivor Space (Used vs Max) | Survivor max | 46.2 MB | 61.0 MB | 65.5 MB | 36.3 MB | 53.8 MB |
| Old Gen (Used vs Max) | PS Old Gen used | 415.7 MB | 945.1 MB | 1,020.8 MB | 85.8 MB | 554.1 MB |
| Old Gen (Used vs Max) | Old Gen max | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB |
| Thread Count | Live threads | 698.37 | 1,137.00 | 1,212.00 | 425.43 | 966.73 |
| Thread Count | Daemon threads | 6.00 | 6.00 | 6.00 | 6.00 | 6.00 |
| Total Heap Used vs Max | Heap used | 682.9 MB | 1,329.2 MB | 1,381.4 MB | 315.2 MB | 862.9 MB |
| Total Heap Used vs Max | Heap max | 1,489.4 MB | 1,507.0 MB | 1,508.5 MB | 1,499.5 MB | 1,481.4 MB |
| Active Outbound Connections | Active connections | 641.37 | 958.00 | 1,199.00 | 398.10 | 864.00 |
| Idle Outbound Connections | Idle connections | 25.10 | 103.00 | 144.00 | 8.70 | 53.70 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Connection Pool Summary | Max | 2,000.00 | 2,000.00 | 2,000.00 | 2,000.00 | 2,000.00 |
| Pool Utilization (%) | Pool utilization | 32.1% | 47.9% | 60.0% | 19.9% | 43.2% |

### capacity-slow-blocking-parallelgc-tuned

- service: `bff-blocking`, pool size: 2000, path: `/api/aggregate`, VUs: 2000, sustain: ?
- JAVA_OPTS: `-XX:+UseParallelGC -XX:MaxGCPauseMillis=200 -XX:GCTimeRatio=9 -XX:SurvivorRatio=4 -XX:ParallelGCThreads=2 -XX:NewSize=650m -XX:MaxNewSize=750m -XX:-UseAdaptiveSizePolicy -XX:MaxHeapFreeRatio=100 -Xms1536m -Xmx1536m -Xlog:gc*:file=/results/20261230-185123/capacity-slow-blocking-parallelgc-tuned/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- env: `{'OUTBOUND_TIMEOUT_MS': '900', 'HTTP_WORKERS': '1200', 'MOCK_WORKERS': '2', 'MOCK_CPUS': '2.0', 'K6_CPUS': '4.0', 'K6_MEMORY': '3G'}`

| offered req/s | done req/s | p50 ms | p95 ms | p99 ms | failed % | problems |
|---|---|---|---|---|---|---|
| 600 | 600 | 501.3 | 592.0 | 600.2 | 0.48 | none |
| 800 | 800 | 501.7 | 592.2 | 600.6 | 0.48 | none |
| 1,000 | 1,000 | 501.8 | 593.4 | 601.8 | 0.51 | none |
| 1,200 | 1,199 | 503.9 | 594.0 | 604.2 | 0.44 | none |
| 1,300 | 1,300 | 502.8 | 593.9 | 605.2 | 0.48 | none |
| 1,400 | 1,399 | 505.2 | 595.2 | 609.5 | 0.52 | none |
| 1,500 | 1,441 | 1,076.5 | 1,753.0 | 2,221.7 | 0.55 | only 1,441 req/s done; p95 1,753 ms over the 900 ms goal |
| 1,600 | 1,572 | 1,122.5 | 1,651.3 | 1,935.0 | 0.48 | p95 1,651 ms over the 900 ms goal |
| 1,800 | 1,596 | 1,170.6 | 1,650.4 | 1,950.0 | 0.51 | only 1,596 req/s done; p95 1,650 ms over the 900 ms goal |
| 2,000 | 1,562 | 1,194.7 | 1,762.6 | 2,147.8 | 0.45 | only 1,562 req/s done; p95 1,763 ms over the 900 ms goal |
| 2,200 | 1,595 | 1,180.9 | 1,668.0 | 1,970.3 | 0.51 | only 1,595 req/s done; p95 1,668 ms over the 900 ms goal |

- GC log: pauses=674, pause_total_ms=10140.33, pause_avg_ms=15.045, pause_p99_ms=87.386, pause_max_ms=103.266, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=0, zgc_minor_cycles=0, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 504.39 | 506.49 | 580.11 | 501.09 | 509.77 |
| HTTP Request Latency (percentiles) | p90 | 607.49 | 602.62 | 908.50 | 599.84 | 622.38 |
| HTTP Request Latency (percentiles) | p95 | 626.70 | 615.77 | 1,110.70 | 613.77 | 652.36 |
| HTTP Request Latency (percentiles) | p99 | 651.08 | 626.29 | 1,427.07 | 624.91 | 703.36 |
| HTTP Requests/sec (throughput) | req/s | 974.99 | 1,369.94 | 1,434.70 | 620.97 | 1,274.84 |
| Process CPU Usage | CPU | 54.1% | 85.8% | 99.5% | 33.9% | 72.9% |
| JVM Heap Memory Used by Pool | PS Eden Space | 214.6 MB | 408.9 MB | 421.7 MB | 237.7 MB | 183.9 MB |
| JVM Heap Memory Used by Pool | PS Old Gen | 56.0 MB | 84.8 MB | 150.6 MB | 33.9 MB | 79.6 MB |
| JVM Heap Memory Used by Pool | PS Survivor Space | 49.4 MB | 68.4 MB | 108.0 MB | 33.0 MB | 65.0 MB |
| JVM Non-Heap Memory | Metaspace | 42.0 MB | 42.2 MB | 42.3 MB | 41.8 MB | 42.2 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.4 MB | 4.4 MB | 4.4 MB | 4.4 MB | 4.4 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 15.1 MB | 15.9 MB | 16.0 MB | 14.3 MB | 15.8 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 5.8 MB | 6.1 MB | 6.1 MB | 5.6 MB | 6.0 MB |
| GC Avg Pause Duration (ms/event) | PS Scavenge avg pause | 11.76 | 15.97 | 34.10 | 7.30 | 16.12 |
| GC Count Rate (events/sec) | PS MarkSweep | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| GC Count Rate (events/sec) | PS Scavenge | 2.06 | 2.87 | 3.05 | 1.32 | 2.70 |
| Allocation Rate (Eden) | Allocated/s | 894.0 MB/s | 1,214.1 MB/s | 1,323.6 MB/s | 571.2 MB/s | 1,166.0 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 0.3 MB/s | 0.5 MB/s | 2.6 MB/s | 0.2 MB/s | 0.3 MB/s |
| Eden Space (Used vs Max) | PS Eden Space used | 214.6 MB | 408.9 MB | 421.7 MB | 237.7 MB | 183.9 MB |
| Eden Space (Used vs Max) | Eden max | 434.0 MB | 434.0 MB | 434.0 MB | 434.0 MB | 434.0 MB |
| Survivor Space (Used vs Max) | PS Survivor Space used | 49.4 MB | 68.4 MB | 108.0 MB | 33.0 MB | 65.0 MB |
| Survivor Space (Used vs Max) | Survivor max | 108.0 MB | 108.0 MB | 108.0 MB | 108.0 MB | 108.0 MB |
| Old Gen (Used vs Max) | PS Old Gen used | 56.0 MB | 84.8 MB | 150.6 MB | 33.9 MB | 79.6 MB |
| Old Gen (Used vs Max) | Old Gen max | 886.0 MB | 886.0 MB | 886.0 MB | 886.0 MB | 886.0 MB |
| Thread Count | Live threads | 599.35 | 846.00 | 1,212.00 | 391.24 | 795.90 |
| Thread Count | Daemon threads | 6.00 | 6.00 | 6.00 | 6.00 | 6.00 |
| Total Heap Used vs Max | Heap used | 320.0 MB | 510.1 MB | 594.8 MB | 304.6 MB | 328.5 MB |
| Total Heap Used vs Max | Heap max | 1,428.0 MB | 1,428.0 MB | 1,428.0 MB | 1,428.0 MB | 1,428.0 MB |
| Active Outbound Connections | Active connections | 557.81 | 809.00 | 1,075.00 | 362.19 | 733.90 |
| Idle Outbound Connections | Idle connections | 19.10 | 25.00 | 267.00 | 12.10 | 32.86 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Connection Pool Summary | Max | 2,000.00 | 2,000.00 | 2,000.00 | 2,000.00 | 2,000.00 |
| Pool Utilization (%) | Pool utilization | 27.9% | 40.5% | 53.8% | 18.1% | 36.7% |

### capacity-slow-reactive-zgc

- service: `bff-reactive`, pool size: 2000, path: `/api/aggregate`, VUs: 2000, sustain: ?
- JAVA_OPTS: `-XX:+UseZGC -Xms1536m -Xmx1536m -Xlog:gc*:file=/results/20261230-185123/capacity-slow-reactive-zgc/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- env: `{'OUTBOUND_TIMEOUT_MS': '900', 'HTTP_WORKERS': '1200', 'MOCK_WORKERS': '2', 'MOCK_CPUS': '2.0', 'K6_CPUS': '4.0', 'K6_MEMORY': '3G'}`

| offered req/s | done req/s | p50 ms | p95 ms | p99 ms | failed % | problems |
|---|---|---|---|---|---|---|
| 600 | 600 | 501.1 | 592.5 | 600.9 | 0.54 | none |
| 800 | 800 | 503.2 | 593.2 | 601.2 | 0.53 | none |
| 1,000 | 999 | 504.4 | 594.4 | 615.6 | 0.52 | none |
| 1,200 | 1,197 | 513.5 | 613.4 | 765.5 | 0.53 | none |
| 1,300 | 1,064 | 1,800.4 | 2,251.9 | 2,443.5 | 0.52 | only 1,064 req/s done; p95 2,252 ms over the 900 ms goal |
| 1,400 | 1,069 | 1,814.5 | 2,301.6 | 2,560.9 | 0.54 | only 1,069 req/s done; p95 2,302 ms over the 900 ms goal |
| 1,500 | 930 | 2,076.4 | 3,017.1 | 3,465.0 | 3.92 | only 930 req/s done; 3.9% failed; p95 3,017 ms over the 900 ms goal |
| 1,600 | 779 | 2,495.5 | 3,379.4 | 3,760.9 | 7.55 | only 779 req/s done; 7.6% failed; p95 3,379 ms over the 900 ms goal |
| 1,800 | 839 | 2,309.5 | 3,111.9 | 3,530.2 | 2.78 | only 839 req/s done; 2.8% failed; p95 3,112 ms over the 900 ms goal |
| 2,000 | 905 | 2,129.5 | 3,066.5 | 3,417.1 | 2.43 | only 905 req/s done; 2.4% failed; p95 3,066 ms over the 900 ms goal |
| 2,200 | 832 | 2,311.9 | 3,356.8 | 3,838.6 | 8.45 | only 832 req/s done; 8.4% failed; p95 3,357 ms over the 900 ms goal |

- GC log: pauses=397, pause_total_ms=12.91, pause_avg_ms=0.033, pause_p99_ms=0.148, pause_max_ms=0.243, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=15, zgc_minor_cycles=107, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 548.27 | 802.54 | 1,407.28 | 501.41 | 640.33 |
| HTTP Request Latency (percentiles) | p90 | 689.27 | 1,647.81 | 1,787.23 | 599.91 | 867.59 |
| HTTP Request Latency (percentiles) | p95 | 720.90 | 1,769.36 | 1,973.80 | 613.88 | 934.69 |
| HTTP Request Latency (percentiles) | p99 | 771.76 | 2,085.90 | 2,128.76 | 625.06 | 1,065.03 |
| HTTP Requests/sec (throughput) | req/s | 805.34 | 1,127.20 | 1,171.56 | 534.19 | 1,055.20 |
| Process CPU Usage | CPU | 64.5% | 99.3% | 100.0% | 42.6% | 88.6% |
| JVM Heap Memory Used by Pool | ZGC Old Generation | 48.0 MB | 74.0 MB | 74.0 MB | 36.5 MB | 59.1 MB |
| JVM Heap Memory Used by Pool | ZGC Young Generation | 663.6 MB | 1,174.0 MB | 1,262.0 MB | 619.2 MB | 734.9 MB |
| JVM Non-Heap Memory | Metaspace | 42.7 MB | 43.0 MB | 43.0 MB | 42.4 MB | 42.9 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.6 MB | 4.6 MB | 4.6 MB | 4.6 MB | 4.6 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 11.3 MB | 12.0 MB | 12.1 MB | 10.5 MB | 11.9 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 6.6 MB | 7.0 MB | 7.0 MB | 6.2 MB | 6.8 MB |
| GC Avg Pause Duration (ms/event) | ZGC Major Pauses avg pause | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| GC Avg Pause Duration (ms/event) | ZGC Minor Pauses avg pause | 0.01 | 0.03 | 0.04 | 0.00 | 0.02 |
| GC Count Rate (events/sec) | ZGC Major Pauses | 0.31 | 0.56 | 0.60 | 0.38 | 0.27 |
| GC Count Rate (events/sec) | ZGC Minor Pauses | 1.23 | 2.56 | 2.83 | 0.52 | 2.03 |
| Allocation Rate (Eden) | Allocated/s | 492.0 MB/s | 706.7 MB/s | 714.8 MB/s | 316.8 MB/s | 656.3 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 1.1 MB/s | 2.1 MB/s | 2.3 MB/s | 0.8 MB/s | 1.8 MB/s |
| Eden Space (Used vs Max) | ZGC Young Generation used | 663.6 MB | 1,174.0 MB | 1,262.0 MB | 619.2 MB | 734.9 MB |
| Eden Space (Used vs Max) | Eden max | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB |
| Old Gen (Used vs Max) | ZGC Old Generation used | 48.0 MB | 74.0 MB | 74.0 MB | 36.5 MB | 59.1 MB |
| Old Gen (Used vs Max) | Old Gen max | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB |
| Thread Count | Live threads | 14.00 | 14.00 | 14.00 | 14.00 | 14.00 |
| Thread Count | Daemon threads | 12.00 | 12.00 | 12.00 | 12.00 | 12.00 |
| Total Heap Used vs Max | Heap used | 711.5 MB | 1,208.0 MB | 1,310.0 MB | 655.7 MB | 794.0 MB |
| Total Heap Used vs Max | Heap max | 3,072.0 MB | 3,072.0 MB | 3,072.0 MB | 3,072.0 MB | 3,072.0 MB |
| Active Outbound Connections | Active connections | 570.18 | 1,453.00 | 1,754.00 | 325.20 | 915.67 |
| Idle Outbound Connections | Idle connections | 34.51 | 97.00 | 377.00 | 11.73 | 75.47 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.60 | 0.00 | 27.00 | 0.00 | 1.80 |
| Connection Pool Summary | Max | 2,000.00 | 2,000.00 | 2,000.00 | 2,000.00 | 2,000.00 |
| Pool Utilization (%) | Pool utilization | 28.5% | 72.7% | 87.7% | 16.3% | 45.8% |

### capacity-slow-golang

- service: `bff-golang`, pool size: 2000, path: `/api/aggregate`, VUs: 2000, sustain: ?
- env: `{'OUTBOUND_TIMEOUT_MS': '900', 'HTTP_WORKERS': '1200', 'MOCK_WORKERS': '2', 'MOCK_CPUS': '2.0', 'K6_CPUS': '4.0', 'K6_MEMORY': '3G'}`

| offered req/s | done req/s | p50 ms | p95 ms | p99 ms | failed % | problems |
|---|---|---|---|---|---|---|
| 600 | 600 | 502.3 | 592.7 | 600.3 | 0.54 | none |
| 800 | 800 | 502.3 | 592.5 | 600.5 | 0.49 | none |
| 1,000 | 997 | 503.9 | 595.5 | 673.1 | 0.50 | none |
| 1,200 | 1,200 | 502.5 | 593.5 | 601.3 | 0.55 | none |
| 1,300 | 1,300 | 502.8 | 593.7 | 602.0 | 0.51 | none |
| 1,400 | 1,400 | 503.4 | 594.6 | 603.7 | 0.52 | none |
| 1,500 | 1,499 | 505.0 | 595.2 | 606.3 | 0.54 | none |
| 1,600 | 1,600 | 505.9 | 596.8 | 608.0 | 0.53 | none |
| 1,800 | 1,797 | 516.3 | 608.5 | 639.5 | 0.49 | none |
| 2,000 | 1,989 | 558.3 | 721.5 | 827.5 | 0.49 | none |
| 2,200 | 2,087 | 887.5 | 1,135.2 | 1,281.9 | 0.47 | only 2,087 req/s done; p95 1,135 ms over the 900 ms goal |


| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| Golang Request Latency (percentiles) | p50 | 508.84 | 542.33 | 615.41 | 502.00 | 521.86 |
| Golang Request Latency (percentiles) | p90 | 594.66 | 666.59 | 797.55 | 582.58 | 618.20 |
| Golang Request Latency (percentiles) | p95 | 609.22 | 694.39 | 912.04 | 592.61 | 641.79 |
| Golang Request Latency (percentiles) | p99 | 672.74 | 792.33 | 1,414.10 | 623.35 | 739.89 |
| Go Throughput | req/s | 1,215.77 | 1,862.45 | 1,988.36 | 739.18 | 1,652.57 |
| Go Error Responses | errors/s | 6.19 | 9.25 | 9.92 | 3.75 | 8.27 |
| Go CPU Usage (share of 2 CPUs) | CPU | 60.8% | 91.7% | 97.3% | 43.3% | 78.6% |
| Go Allocation Rate | Allocated/s | 1,090.3 MB/s | 1,671.8 MB/s | 1,778.9 MB/s | 663.5 MB/s | 1,481.9 MB/s |
| Go Heap | Heap in use | 145.3 MB | 300.5 MB | 362.0 MB | 81.5 MB | 214.8 MB |
| Go Heap | Next GC target | 189.3 MB | 339.9 MB | 424.4 MB | 112.7 MB | 269.4 MB |
| Go GC Avg Pause Duration (ms/event) | avg pause | 0.07 | 0.15 | 0.20 | 0.06 | 0.08 |
| Go GC Count Rate | GC/s | 14.50 | 15.90 | 17.00 | 15.36 | 13.71 |
| Go Goroutines | goroutines | 2,987.16 | 5,689.00 | 7,349.00 | 1,760.58 | 4,382.88 |

### heap-reactive-zgc-1024m

- service: `bff-reactive`, pool size: 1000, path: `/api/aggregate`, VUs: 600, sustain: 8m
- JAVA_OPTS: `-XX:+UseZGC -Xms1024m -Xmx1024m -Xlog:gc*:file=/results/20261230-185123/heap-reactive-zgc-1024m/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- env: `{'OUTBOUND_TIMEOUT_MS': '900', 'HTTP_WORKERS': '700'}`
- GC log: pauses=1479, pause_total_ms=41.78, pause_avg_ms=0.028, pause_p99_ms=0.057, pause_max_ms=0.481, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=26, zgc_minor_cycles=450, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 507.65 | 527.85 | 580.17 | 514.47 | 503.60 |
| HTTP Request Latency (percentiles) | p90 | 609.52 | 668.95 | 775.22 | 625.90 | 600.58 |
| HTTP Request Latency (percentiles) | p95 | 626.67 | 748.93 | 848.67 | 650.12 | 614.26 |
| HTTP Request Latency (percentiles) | p99 | 659.29 | 923.32 | 1,069.41 | 705.77 | 625.21 |
| HTTP Requests/sec (throughput) | req/s | 977.86 | 1,064.96 | 1,070.40 | 938.43 | 1,002.10 |
| Process CPU Usage | CPU | 68.4% | 79.0% | 100.0% | 71.8% | 66.2% |
| JVM Heap Memory Used by Pool | ZGC Old Generation | 62.1 MB | 102.0 MB | 136.0 MB | 73.1 MB | 55.9 MB |
| JVM Heap Memory Used by Pool | ZGC Young Generation | 438.0 MB | 774.0 MB | 846.0 MB | 427.8 MB | 469.3 MB |
| JVM Non-Heap Memory | Metaspace | 42.9 MB | 43.0 MB | 43.0 MB | 42.7 MB | 43.0 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.6 MB | 4.6 MB | 4.6 MB | 4.6 MB | 4.6 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 5.9 MB | 10.9 MB | 11.0 MB | 8.4 MB | 4.7 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 5.7 MB | 6.6 MB | 6.7 MB | 6.1 MB | 5.7 MB |
| GC Avg Pause Duration (ms/event) | ZGC Major Pauses avg pause | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| GC Avg Pause Duration (ms/event) | ZGC Minor Pauses avg pause | 0.01 | 0.02 | 0.04 | 0.01 | 0.01 |
| GC Count Rate (events/sec) | ZGC Major Pauses | 0.24 | 0.48 | 0.60 | 0.21 | 0.27 |
| GC Count Rate (events/sec) | ZGC Minor Pauses | 2.62 | 3.36 | 4.26 | 2.86 | 2.47 |
| Allocation Rate (Eden) | Allocated/s | 628.0 MB/s | 691.0 MB/s | 701.0 MB/s | 604.6 MB/s | 642.0 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 1.9 MB/s | 3.6 MB/s | 9.2 MB/s | 2.5 MB/s | 1.7 MB/s |
| Eden Space (Used vs Max) | ZGC Young Generation used | 438.0 MB | 774.0 MB | 846.0 MB | 427.8 MB | 469.3 MB |
| Eden Space (Used vs Max) | Eden max | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB |
| Old Gen (Used vs Max) | ZGC Old Generation used | 62.1 MB | 102.0 MB | 136.0 MB | 73.1 MB | 55.9 MB |
| Old Gen (Used vs Max) | Old Gen max | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB |
| Thread Count | Live threads | 14.00 | 14.00 | 14.00 | 14.00 | 14.00 |
| Thread Count | Daemon threads | 12.00 | 12.00 | 12.00 | 12.00 | 12.00 |
| Total Heap Used vs Max | Heap used | 500.1 MB | 832.0 MB | 896.0 MB | 500.9 MB | 525.2 MB |
| Total Heap Used vs Max | Heap max | 2,048.0 MB | 2,048.0 MB | 2,048.0 MB | 2,048.0 MB | 2,048.0 MB |
| Active Outbound Connections | Active connections | 539.51 | 562.00 | 567.00 | 538.38 | 539.94 |
| Idle Outbound Connections | Idle connections | 25.65 | 49.00 | 116.00 | 25.94 | 25.65 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.02 | 0.00 | 1.00 | 0.00 | 0.03 |
| Connection Pool Summary | Max | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 |
| Pool Utilization (%) | Pool utilization | 54.0% | 56.2% | 56.7% | 53.8% | 54.0% |

### heap-reactive-zgc-512m

- service: `bff-reactive`, pool size: 1000, path: `/api/aggregate`, VUs: 600, sustain: 8m
- JAVA_OPTS: `-XX:+UseZGC -Xms512m -Xmx512m -Xlog:gc*:file=/results/20261230-185123/heap-reactive-zgc-512m/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- env: `{'OUTBOUND_TIMEOUT_MS': '900', 'HTTP_WORKERS': '700'}`
- GC log: pauses=12772, pause_total_ms=287.09, pause_avg_ms=0.022, pause_p99_ms=0.048, pause_max_ms=0.729, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=705, zgc_minor_cycles=3031, allocation_stalls=11739, allocation_stall_max_ms=247.81

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 581.24 | 616.60 | 624.94 | 594.64 | 569.38 |
| HTTP Request Latency (percentiles) | p90 | 750.77 | 847.07 | 865.00 | 787.28 | 717.52 |
| HTTP Request Latency (percentiles) | p95 | 811.62 | 920.61 | 947.14 | 856.40 | 768.62 |
| HTTP Request Latency (percentiles) | p99 | 956.65 | 1,106.10 | 1,178.98 | 1,019.63 | 894.51 |
| HTTP Requests/sec (throughput) | req/s | 839.39 | 924.94 | 934.52 | 800.04 | 852.37 |
| Process CPU Usage | CPU | 95.6% | 99.3% | 100.0% | 94.9% | 96.4% |
| JVM Heap Memory Used by Pool | ZGC Old Generation | 295.5 MB | 472.0 MB | 488.0 MB | 317.1 MB | 296.9 MB |
| JVM Heap Memory Used by Pool | ZGC Young Generation | 152.1 MB | 264.0 MB | 408.0 MB | 128.7 MB | 159.4 MB |
| JVM Non-Heap Memory | Metaspace | 42.7 MB | 42.8 MB | 42.9 MB | 42.5 MB | 42.8 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.5 MB | 4.5 MB | 4.6 MB | 4.5 MB | 4.5 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 11.7 MB | 12.0 MB | 12.0 MB | 11.3 MB | 12.0 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 7.3 MB | 7.7 MB | 7.7 MB | 6.9 MB | 7.6 MB |
| GC Avg Pause Duration (ms/event) | ZGC Major Pauses avg pause | 0.01 | 0.02 | 0.02 | 0.01 | 0.01 |
| GC Avg Pause Duration (ms/event) | ZGC Minor Pauses avg pause | 0.01 | 0.01 | 0.02 | 0.01 | 0.00 |
| GC Count Rate (events/sec) | ZGC Major Pauses | 5.81 | 6.75 | 6.91 | 5.11 | 6.18 |
| GC Count Rate (events/sec) | ZGC Minor Pauses | 19.06 | 22.81 | 23.52 | 16.56 | 20.15 |
| Allocation Rate (Eden) | Allocated/s | 719.3 MB/s | 783.8 MB/s | 796.7 MB/s | 684.7 MB/s | 727.8 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 215.7 MB/s | 250.4 MB/s | 273.5 MB/s | 198.9 MB/s | 222.4 MB/s |
| Eden Space (Used vs Max) | ZGC Young Generation used | 152.1 MB | 264.0 MB | 408.0 MB | 128.7 MB | 159.4 MB |
| Eden Space (Used vs Max) | Eden max | 512.0 MB | 512.0 MB | 512.0 MB | 512.0 MB | 512.0 MB |
| Old Gen (Used vs Max) | ZGC Old Generation used | 295.5 MB | 472.0 MB | 488.0 MB | 317.1 MB | 296.9 MB |
| Old Gen (Used vs Max) | Old Gen max | 512.0 MB | 512.0 MB | 512.0 MB | 512.0 MB | 512.0 MB |
| Thread Count | Live threads | 14.00 | 14.00 | 14.00 | 14.00 | 14.00 |
| Thread Count | Daemon threads | 12.00 | 12.00 | 12.00 | 12.00 | 12.00 |
| Total Heap Used vs Max | Heap used | 447.7 MB | 512.0 MB | 512.0 MB | 445.8 MB | 456.3 MB |
| Total Heap Used vs Max | Heap max | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB |
| Active Outbound Connections | Active connections | 518.61 | 566.00 | 573.00 | 511.55 | 514.30 |
| Idle Outbound Connections | Idle connections | 61.40 | 122.00 | 170.00 | 68.21 | 64.15 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.11 | 0.00 | 8.00 | 0.00 | 0.27 |
| Connection Pool Summary | Max | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 |
| Pool Utilization (%) | Pool utilization | 51.9% | 56.6% | 57.3% | 51.2% | 51.4% |

### heap-reactive-zgc-256m

- service: `bff-reactive`, pool size: 1000, path: `/api/aggregate`, VUs: 600, sustain: 8m
- JAVA_OPTS: `-XX:+UseZGC -Xms256m -Xmx256m -Xlog:gc*:file=/results/20261230-185123/heap-reactive-zgc-256m/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- env: `{'OUTBOUND_TIMEOUT_MS': '900', 'HTTP_WORKERS': '700'}`
- GC log: pauses=19916, pause_total_ms=332.63, pause_avg_ms=0.017, pause_p99_ms=0.043, pause_max_ms=1.247, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=910, zgc_minor_cycles=4753, allocation_stalls=22610, allocation_stall_max_ms=389.44

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 820.48 | 899.35 | 911.12 | 840.07 | 804.98 |
| HTTP Request Latency (percentiles) | p90 | 1,115.04 | 1,251.77 | 1,276.29 | 1,132.75 | 1,094.68 |
| HTTP Request Latency (percentiles) | p95 | 1,261.94 | 1,367.08 | 1,386.33 | 1,274.78 | 1,248.59 |
| HTTP Request Latency (percentiles) | p99 | 1,466.99 | 1,657.94 | 1,747.67 | 1,467.28 | 1,486.93 |
| HTTP Requests/sec (throughput) | req/s | 555.44 | 612.80 | 645.44 | 541.88 | 563.93 |
| Process CPU Usage | CPU | 87.4% | 93.4% | 94.5% | 87.8% | 86.9% |
| JVM Heap Memory Used by Pool | ZGC Old Generation | 155.3 MB | 232.0 MB | 252.0 MB | 160.1 MB | 147.6 MB |
| JVM Heap Memory Used by Pool | ZGC Young Generation | 61.1 MB | 140.0 MB | 168.0 MB | 61.4 MB | 60.9 MB |
| JVM Non-Heap Memory | Metaspace | 42.7 MB | 42.9 MB | 42.9 MB | 42.5 MB | 42.9 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.5 MB | 4.5 MB | 4.5 MB | 4.5 MB | 4.5 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 11.6 MB | 11.9 MB | 11.9 MB | 11.1 MB | 11.9 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 7.5 MB | 8.0 MB | 8.0 MB | 7.1 MB | 7.9 MB |
| GC Avg Pause Duration (ms/event) | ZGC Major Pauses avg pause | 0.01 | 0.02 | 0.02 | 0.01 | 0.01 |
| GC Avg Pause Duration (ms/event) | ZGC Minor Pauses avg pause | 0.01 | 0.01 | 0.01 | 0.00 | 0.01 |
| GC Count Rate (events/sec) | ZGC Major Pauses | 11.24 | 12.60 | 13.20 | 10.83 | 11.58 |
| GC Count Rate (events/sec) | ZGC Minor Pauses | 32.50 | 36.56 | 38.20 | 32.16 | 32.77 |
| Allocation Rate (Eden) | Allocated/s | 547.3 MB/s | 597.9 MB/s | 641.4 MB/s | 536.1 MB/s | 554.1 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 266.8 MB/s | 298.7 MB/s | 316.3 MB/s | 256.2 MB/s | 272.8 MB/s |
| Eden Space (Used vs Max) | ZGC Young Generation used | 61.1 MB | 140.0 MB | 168.0 MB | 61.4 MB | 60.9 MB |
| Eden Space (Used vs Max) | Eden max | 256.0 MB | 256.0 MB | 256.0 MB | 256.0 MB | 256.0 MB |
| Old Gen (Used vs Max) | ZGC Old Generation used | 155.3 MB | 232.0 MB | 252.0 MB | 160.1 MB | 147.6 MB |
| Old Gen (Used vs Max) | Old Gen max | 256.0 MB | 256.0 MB | 256.0 MB | 256.0 MB | 256.0 MB |
| Thread Count | Live threads | 14.00 | 14.00 | 14.00 | 14.00 | 14.00 |
| Thread Count | Daemon threads | 12.00 | 12.00 | 12.00 | 12.00 | 12.00 |
| Total Heap Used vs Max | Heap used | 216.4 MB | 256.0 MB | 256.0 MB | 221.5 MB | 208.5 MB |
| Total Heap Used vs Max | Heap max | 512.0 MB | 512.0 MB | 512.0 MB | 512.0 MB | 512.0 MB |
| Active Outbound Connections | Active connections | 483.28 | 583.00 | 601.00 | 495.62 | 459.47 |
| Idle Outbound Connections | Idle connections | 110.26 | 223.00 | 321.00 | 97.06 | 133.29 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.88 | 1.00 | 41.00 | 0.03 | 1.03 |
| Connection Pool Summary | Max | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 |
| Pool Utilization (%) | Pool utilization | 48.3% | 58.3% | 60.1% | 49.6% | 45.9% |

### heap-reactive-parallelgc-512m

- service: `bff-reactive`, pool size: 1000, path: `/api/aggregate`, VUs: 600, sustain: 8m
- JAVA_OPTS: `-XX:+UseParallelGC -Xms512m -Xmx512m -Xlog:gc*:file=/results/20261230-185123/heap-reactive-parallelgc-512m/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- env: `{'OUTBOUND_TIMEOUT_MS': '900', 'HTTP_WORKERS': '700'}`
- GC log: pauses=3208, pause_total_ms=76698.0, pause_avg_ms=23.908, pause_p99_ms=85.696, pause_max_ms=190.537, full_gcs=453, full_gc_max_ms=190.537, heap_after_last_full_gc_mb=82, zgc_major_cycles=0, zgc_minor_cycles=0, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 517.71 | 526.09 | 531.36 | 514.52 | 520.18 |
| HTTP Request Latency (percentiles) | p90 | 610.76 | 617.85 | 625.54 | 608.13 | 612.53 |
| HTTP Request Latency (percentiles) | p95 | 625.23 | 648.12 | 682.36 | 620.48 | 627.04 |
| HTTP Request Latency (percentiles) | p99 | 704.17 | 712.72 | 797.64 | 694.01 | 709.18 |
| HTTP Requests/sec (throughput) | req/s | 946.16 | 1,023.80 | 1,042.44 | 951.62 | 936.94 |
| Process CPU Usage | CPU | 69.1% | 76.3% | 84.6% | 66.5% | 70.9% |
| JVM Heap Memory Used by Pool | PS Eden Space | 38.7 MB | 77.4 MB | 79.5 MB | 39.4 MB | 37.9 MB |
| JVM Heap Memory Used by Pool | PS Old Gen | 176.6 MB | 308.5 MB | 324.9 MB | 179.2 MB | 171.9 MB |
| JVM Heap Memory Used by Pool | PS Survivor Space | 35.5 MB | 44.5 MB | 45.0 MB | 35.3 MB | 38.4 MB |
| JVM Non-Heap Memory | Metaspace | 42.8 MB | 42.9 MB | 42.9 MB | 42.7 MB | 42.8 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.6 MB | 4.6 MB | 4.6 MB | 4.6 MB | 4.6 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 10.6 MB | 10.9 MB | 10.9 MB | 10.2 MB | 10.9 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 5.8 MB | 6.1 MB | 6.1 MB | 5.5 MB | 6.0 MB |
| GC Avg Pause Duration (ms/event) | PS MarkSweep avg pause | 65.09 | 74.59 | 80.41 | 59.98 | 68.59 |
| GC Avg Pause Duration (ms/event) | PS Scavenge avg pause | 16.71 | 18.95 | 21.62 | 15.44 | 17.84 |
| GC Count Rate (events/sec) | PS MarkSweep | 0.86 | 0.92 | 0.96 | 0.87 | 0.85 |
| GC Count Rate (events/sec) | PS Scavenge | 5.24 | 5.84 | 5.96 | 5.31 | 5.16 |
| Allocation Rate (Eden) | Allocated/s | 480.1 MB/s | 521.3 MB/s | 530.0 MB/s | 482.9 MB/s | 475.5 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 186.0 MB/s | 202.2 MB/s | 206.5 MB/s | 187.2 MB/s | 184.1 MB/s |
| Eden Space (Used vs Max) | PS Eden Space used | 38.7 MB | 77.4 MB | 79.5 MB | 39.4 MB | 37.9 MB |
| Eden Space (Used vs Max) | Eden max | 78.8 MB | 80.5 MB | 81.5 MB | 78.1 MB | 79.4 MB |
| Survivor Space (Used vs Max) | PS Survivor Space used | 35.5 MB | 44.5 MB | 45.0 MB | 35.3 MB | 38.4 MB |
| Survivor Space (Used vs Max) | Survivor max | 45.8 MB | 47.5 MB | 56.5 MB | 46.0 MB | 45.5 MB |
| Old Gen (Used vs Max) | PS Old Gen used | 176.6 MB | 308.5 MB | 324.9 MB | 179.2 MB | 171.9 MB |
| Old Gen (Used vs Max) | Old Gen max | 341.5 MB | 341.5 MB | 341.5 MB | 341.5 MB | 341.5 MB |
| Thread Count | Live threads | 14.00 | 14.00 | 14.00 | 14.00 | 14.00 |
| Thread Count | Daemon threads | 12.00 | 12.00 | 12.00 | 12.00 | 12.00 |
| Total Heap Used vs Max | Heap used | 250.7 MB | 387.4 MB | 440.5 MB | 253.8 MB | 248.2 MB |
| Total Heap Used vs Max | Heap max | 466.1 MB | 467.0 MB | 467.5 MB | 465.7 MB | 466.5 MB |
| Active Outbound Connections | Active connections | 523.80 | 566.00 | 579.00 | 535.56 | 509.88 |
| Idle Outbound Connections | Idle connections | 47.67 | 167.00 | 201.00 | 33.21 | 64.06 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.07 | 0.00 | 5.00 | 0.00 | 0.18 |
| Connection Pool Summary | Max | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 |
| Pool Utilization (%) | Pool utilization | 52.4% | 56.6% | 57.9% | 53.6% | 51.0% |

### heap-reactive-parallelgc-256m

- service: `bff-reactive`, pool size: 1000, path: `/api/aggregate`, VUs: 600, sustain: 8m
- JAVA_OPTS: `-XX:+UseParallelGC -Xms256m -Xmx256m -Xlog:gc*:file=/results/20261230-185123/heap-reactive-parallelgc-256m/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- env: `{'OUTBOUND_TIMEOUT_MS': '900', 'HTTP_WORKERS': '700'}`
- GC log: pauses=8382, pause_total_ms=135765.65, pause_avg_ms=16.197, pause_p99_ms=85.658, pause_max_ms=158.712, full_gcs=1250, full_gc_max_ms=158.712, heap_after_last_full_gc_mb=73, zgc_major_cycles=0, zgc_minor_cycles=0, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 534.07 | 538.85 | 544.39 | 533.54 | 534.74 |
| HTTP Request Latency (percentiles) | p90 | 627.15 | 640.33 | 655.19 | 626.98 | 627.54 |
| HTTP Request Latency (percentiles) | p95 | 671.60 | 683.81 | 690.58 | 668.88 | 673.92 |
| HTTP Request Latency (percentiles) | p99 | 717.73 | 741.77 | 761.46 | 714.72 | 717.51 |
| HTTP Requests/sec (throughput) | req/s | 912.21 | 986.25 | 1,009.08 | 902.62 | 919.39 |
| Process CPU Usage | CPU | 77.7% | 81.6% | 87.6% | 77.3% | 77.9% |
| JVM Heap Memory Used by Pool | PS Eden Space | 16.2 MB | 27.0 MB | 28.6 MB | 15.5 MB | 16.1 MB |
| JVM Heap Memory Used by Pool | PS Old Gen | 109.5 MB | 156.4 MB | 168.2 MB | 102.8 MB | 111.0 MB |
| JVM Heap Memory Used by Pool | PS Survivor Space | 13.6 MB | 27.5 MB | 28.0 MB | 13.4 MB | 13.6 MB |
| JVM Non-Heap Memory | Metaspace | 42.7 MB | 42.8 MB | 42.8 MB | 42.6 MB | 42.8 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.5 MB | 4.6 MB | 4.6 MB | 4.6 MB | 4.5 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 10.6 MB | 10.8 MB | 10.8 MB | 10.3 MB | 10.8 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 5.9 MB | 6.3 MB | 6.3 MB | 5.6 MB | 6.2 MB |
| GC Avg Pause Duration (ms/event) | PS MarkSweep avg pause | 63.95 | 67.31 | 69.94 | 63.23 | 64.42 |
| GC Avg Pause Duration (ms/event) | PS Scavenge avg pause | 7.37 | 7.84 | 8.17 | 7.32 | 7.37 |
| GC Count Rate (events/sec) | PS MarkSweep | 2.38 | 2.60 | 2.72 | 2.37 | 2.39 |
| GC Count Rate (events/sec) | PS Scavenge | 13.58 | 14.72 | 14.96 | 13.39 | 13.71 |
| Allocation Rate (Eden) | Allocated/s | 463.5 MB/s | 501.9 MB/s | 512.4 MB/s | 458.8 MB/s | 467.0 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 174.4 MB/s | 188.6 MB/s | 191.0 MB/s | 172.8 MB/s | 175.9 MB/s |
| Eden Space (Used vs Max) | PS Eden Space used | 16.2 MB | 27.0 MB | 28.6 MB | 15.5 MB | 16.1 MB |
| Eden Space (Used vs Max) | Eden max | 29.2 MB | 30.0 MB | 33.0 MB | 29.1 MB | 29.3 MB |
| Survivor Space (Used vs Max) | PS Survivor Space used | 13.6 MB | 27.5 MB | 28.0 MB | 13.4 MB | 13.6 MB |
| Survivor Space (Used vs Max) | Survivor max | 27.9 MB | 28.0 MB | 28.0 MB | 28.0 MB | 27.8 MB |
| Old Gen (Used vs Max) | PS Old Gen used | 109.5 MB | 156.4 MB | 168.2 MB | 102.8 MB | 111.0 MB |
| Old Gen (Used vs Max) | Old Gen max | 171.0 MB | 171.0 MB | 171.0 MB | 171.0 MB | 171.0 MB |
| Thread Count | Live threads | 14.00 | 14.00 | 14.00 | 14.00 | 14.00 |
| Thread Count | Daemon threads | 12.00 | 12.00 | 12.00 | 12.00 | 12.00 |
| Total Heap Used vs Max | Heap used | 139.4 MB | 192.9 MB | 203.2 MB | 131.7 MB | 140.6 MB |
| Total Heap Used vs Max | Heap max | 228.1 MB | 228.5 MB | 230.5 MB | 228.1 MB | 228.1 MB |
| Active Outbound Connections | Active connections | 523.03 | 562.00 | 578.00 | 506.68 | 534.44 |
| Idle Outbound Connections | Idle connections | 46.64 | 120.00 | 193.00 | 60.59 | 36.53 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.01 | 0.00 | 1.00 | 0.03 | 0.00 |
| Connection Pool Summary | Max | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 | 1,000.00 |
| Pool Utilization (%) | Pool utilization | 52.3% | 56.2% | 57.8% | 50.7% | 53.4% |
