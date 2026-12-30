# Benchmark run `20261229-194819`

Client-side numbers (req/s, latency, errors) come from k6 and cover the whole test.
Server-side numbers come from the Grafana dashboard queries and the GC log, steady state only.
`-` means not measured. k6 is a closed loop (fixed VUs), so throughput and latency move together.

## Comparison

| scenario | req/s | p50 ms | p95 ms | p99 ms | errors % | CPU % | alloc MB/s | promoted MB/s | heap max MB | GC avg ms | GC max ms | GC time % | full GCs |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| blocking-parallelgc-default | 2,388 | 21.0 | 24.0 | 45.4 | 0.00 | 53 | 710 | 0.09 | 569 | 2.42 | 8.7 | 0.34 | 0 |
| blocking-parallelgc-tuned | 2,347 | 21.0 | 26.9 | 58.6 | 0.00 | 54 | 699 | 0.07 | 474 | 2.62 | 13.9 | 0.42 | 0 |
| blocking-zgc | 2,380 | 20.9 | 22.8 | 39.7 | 0.00 | 55 | 774 | 0.90 | 1,412 | 0.03 | 0.3 | 0.01 | 0 |
| reactive-parallelgc-default | 2,371 | 21.0 | 22.9 | 43.9 | 0.00 | 52 | 362 | 0.01 | 530 | 2.13 | 45.2 | 0.15 | 0 |
| reactive-parallelgc-tuned | 2,360 | 21.0 | 23.8 | 44.6 | 0.00 | 54 | 358 | 0.01 | 452 | 2.10 | 8.5 | 0.17 | 0 |
| reactive-zgc | 2,368 | 21.0 | 22.9 | 40.5 | 0.00 | 57 | 433 | 0.33 | 1,440 | 0.03 | 0.2 | 0.00 | 0 |
| golang | 2,359 | 21.0 | 25.0 | 41.6 | 0.00 | 54 | 539 | - | 12 | 0.04 | - | - | - |

## Changes against baseline

Differences under about 5% are probably noise; each scenario ran once.

- **blocking-parallelgc-tuned** vs blocking-parallelgc-default: req/s -1.7%, p50 +0.3%, p95 +11.8%, p99 +29.0%, CPU +2.8%, GC time +24.6%
- **blocking-zgc** vs blocking-parallelgc-default: req/s -0.3%, p50 -0.2%, p95 -5.0%, p99 -12.6%, CPU +4.4%, GC time -98.3%
- **reactive-parallelgc-default** vs blocking-parallelgc-default: req/s -0.7%, p50 +0.1%, p95 -4.6%, p99 -3.3%, CPU -1.4%, GC time -55.4%
- **reactive-parallelgc-tuned** vs reactive-parallelgc-default: req/s -0.4%, p50 +0.2%, p95 +3.8%, p99 +1.5%, CPU +4.0%, GC time +14.9%
- **reactive-zgc** vs reactive-parallelgc-default: req/s -0.1%, p50 +0.1%, p95 -0.2%, p99 -7.8%, CPU +9.3%, GC time -97.5%
- **golang** vs blocking-parallelgc-default: req/s -1.2%, p50 +0.3%, p95 +4.1%, p99 -8.5%, CPU +2.9%

## Automatic findings

None.

## Per scenario detail

### blocking-parallelgc-default

- service: `bff-blocking`, pool size: 200, VUs: 200, sustain: 8m
- JAVA_OPTS: `-XX:+UseParallelGC -Xms1536m -Xmx1536m -Xlog:gc*:file=/results/20261229-194819/blocking-parallelgc-default/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- GC log: pauses=705, pause_total_ms=1709.24, pause_avg_ms=2.424, pause_p99_ms=4.486, pause_max_ms=8.739, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=0, zgc_minor_cycles=0, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 19.64 | 19.68 | 19.69 | 19.63 | 19.66 |
| HTTP Request Latency (percentiles) | p90 | 21.93 | 22.00 | 22.02 | 21.91 | 21.96 |
| HTTP Request Latency (percentiles) | p95 | 22.21 | 22.29 | 22.31 | 22.19 | 22.25 |
| HTTP Request Latency (percentiles) | p99 | 25.37 | 26.45 | 26.70 | 25.00 | 26.02 |
| HTTP Requests/sec (throughput) | req/s | 2,624.01 | 2,753.68 | 2,762.80 | 2,599.94 | 2,620.78 |
| Process CPU Usage | CPU | 52.8% | 55.0% | 57.1% | 53.1% | 52.3% |
| JVM Heap Memory Used by Pool | PS Eden Space | 266.5 MB | 497.1 MB | 507.5 MB | 281.2 MB | 265.8 MB |
| JVM Heap Memory Used by Pool | PS Old Gen | 48.1 MB | 67.4 MB | 68.6 MB | 31.5 MB | 64.3 MB |
| JVM Heap Memory Used by Pool | PS Survivor Space | 0.8 MB | 1.2 MB | 1.5 MB | 0.8 MB | 0.8 MB |
| JVM Non-Heap Memory | Metaspace | 42.0 MB | 42.1 MB | 42.1 MB | 41.7 MB | 42.1 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.4 MB | 4.4 MB | 4.4 MB | 4.4 MB | 4.4 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 14.9 MB | 15.6 MB | 15.6 MB | 14.1 MB | 15.5 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 5.6 MB | 5.9 MB | 5.9 MB | 5.5 MB | 5.8 MB |
| GC Avg Pause Duration (ms/event) | PS Scavenge avg pause | 2.17 | 2.38 | 2.42 | 2.11 | 2.22 |
| GC Count Rate (events/sec) | PS MarkSweep | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| GC Count Rate (events/sec) | PS Scavenge | 1.39 | 1.48 | 1.50 | 1.38 | 1.39 |
| Allocation Rate (Eden) | Allocated/s | 709.7 MB/s | 753.3 MB/s | 763.3 MB/s | 702.9 MB/s | 708.6 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 0.1 MB/s | 0.2 MB/s | 0.2 MB/s | 0.1 MB/s | 0.1 MB/s |
| Eden Space (Used vs Max) | PS Eden Space used | 266.5 MB | 497.1 MB | 507.5 MB | 281.2 MB | 265.8 MB |
| Eden Space (Used vs Max) | Eden max | 509.0 MB | 509.0 MB | 510.0 MB | 508.9 MB | 509.0 MB |
| Survivor Space (Used vs Max) | PS Survivor Space used | 0.8 MB | 1.2 MB | 1.5 MB | 0.8 MB | 0.8 MB |
| Survivor Space (Used vs Max) | Survivor max | 1.5 MB | 1.5 MB | 2.5 MB | 1.5 MB | 1.5 MB |
| Old Gen (Used vs Max) | PS Old Gen used | 48.1 MB | 67.4 MB | 68.6 MB | 31.5 MB | 64.3 MB |
| Old Gen (Used vs Max) | Old Gen max | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB |
| Thread Count | Live threads | 173.26 | 174.00 | 174.00 | 171.73 | 174.00 |
| Thread Count | Daemon threads | 6.00 | 6.00 | 6.00 | 6.00 | 6.00 |
| Total Heap Used vs Max | Heap used | 315.4 MB | 539.0 MB | 568.7 MB | 313.5 MB | 330.9 MB |
| Total Heap Used vs Max | Heap max | 1,534.5 MB | 1,534.5 MB | 1,535.0 MB | 1,534.5 MB | 1,534.5 MB |
| Active Outbound Connections | Active connections | 56.75 | 69.00 | 76.00 | 57.85 | 55.30 |
| Idle Outbound Connections | Idle connections | 72.06 | 98.00 | 116.00 | 64.15 | 80.88 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Connection Pool Summary | Max | 200.00 | 200.00 | 200.00 | 200.00 | 200.00 |
| Pool Utilization (%) | Pool utilization | 28.4% | 34.5% | 38.0% | 28.9% | 27.7% |

### blocking-parallelgc-tuned

- service: `bff-blocking`, pool size: 200, VUs: 200, sustain: 8m
- JAVA_OPTS: `-XX:+UseParallelGC -XX:MaxGCPauseMillis=200 -XX:GCTimeRatio=9 -XX:SurvivorRatio=4 -XX:ParallelGCThreads=2 -XX:NewSize=650m -XX:MaxNewSize=750m -XX:-UseAdaptiveSizePolicy -XX:MaxHeapFreeRatio=100 -Xms1536m -Xmx1536m -Xlog:gc*:file=/results/20261229-194819/blocking-parallelgc-tuned/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- GC log: pauses=818, pause_total_ms=2141.8, pause_avg_ms=2.618, pause_p99_ms=6.307, pause_max_ms=13.878, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=0, zgc_minor_cycles=0, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 19.68 | 19.78 | 19.85 | 19.63 | 19.70 |
| HTTP Request Latency (percentiles) | p90 | 22.01 | 22.18 | 22.32 | 21.92 | 22.03 |
| HTTP Request Latency (percentiles) | p95 | 22.46 | 24.07 | 25.06 | 22.22 | 22.55 |
| HTTP Request Latency (percentiles) | p99 | 26.25 | 27.54 | 27.84 | 25.01 | 26.74 |
| HTTP Requests/sec (throughput) | req/s | 2,583.34 | 2,746.30 | 2,769.95 | 2,609.46 | 2,568.26 |
| Process CPU Usage | CPU | 54.3% | 57.6% | 57.8% | 53.6% | 53.5% |
| JVM Heap Memory Used by Pool | PS Eden Space | 211.1 MB | 412.3 MB | 426.5 MB | 215.2 MB | 220.8 MB |
| JVM Heap Memory Used by Pool | PS Old Gen | 39.2 MB | 53.1 MB | 54.6 MB | 28.3 MB | 49.4 MB |
| JVM Heap Memory Used by Pool | PS Survivor Space | 1.3 MB | 2.1 MB | 2.5 MB | 1.4 MB | 1.2 MB |
| JVM Non-Heap Memory | Metaspace | 42.0 MB | 42.1 MB | 42.1 MB | 41.8 MB | 42.1 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.4 MB | 4.4 MB | 4.4 MB | 4.4 MB | 4.4 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 15.1 MB | 15.7 MB | 15.8 MB | 14.3 MB | 15.7 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 5.8 MB | 6.0 MB | 6.0 MB | 5.5 MB | 5.9 MB |
| GC Avg Pause Duration (ms/event) | PS Scavenge avg pause | 2.27 | 2.69 | 2.76 | 2.11 | 2.25 |
| GC Count Rate (events/sec) | PS MarkSweep | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| GC Count Rate (events/sec) | PS Scavenge | 1.61 | 1.72 | 1.72 | 1.63 | 1.60 |
| Allocation Rate (Eden) | Allocated/s | 698.6 MB/s | 737.8 MB/s | 746.5 MB/s | 705.8 MB/s | 694.8 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 0.1 MB/s | 0.1 MB/s | 0.1 MB/s | 0.1 MB/s | 0.1 MB/s |
| Eden Space (Used vs Max) | PS Eden Space used | 211.1 MB | 412.3 MB | 426.5 MB | 215.2 MB | 220.8 MB |
| Eden Space (Used vs Max) | Eden max | 434.0 MB | 434.0 MB | 434.0 MB | 434.0 MB | 434.0 MB |
| Survivor Space (Used vs Max) | PS Survivor Space used | 1.3 MB | 2.1 MB | 2.5 MB | 1.4 MB | 1.2 MB |
| Survivor Space (Used vs Max) | Survivor max | 108.0 MB | 108.0 MB | 108.0 MB | 108.0 MB | 108.0 MB |
| Old Gen (Used vs Max) | PS Old Gen used | 39.2 MB | 53.1 MB | 54.6 MB | 28.3 MB | 49.4 MB |
| Old Gen (Used vs Max) | Old Gen max | 886.0 MB | 886.0 MB | 886.0 MB | 886.0 MB | 886.0 MB |
| Thread Count | Live threads | 156.19 | 163.00 | 166.00 | 143.70 | 162.70 |
| Thread Count | Daemon threads | 6.00 | 6.00 | 6.00 | 6.00 | 6.00 |
| Total Heap Used vs Max | Heap used | 251.6 MB | 457.0 MB | 474.2 MB | 244.9 MB | 271.3 MB |
| Total Heap Used vs Max | Heap max | 1,428.0 MB | 1,428.0 MB | 1,428.0 MB | 1,428.0 MB | 1,428.0 MB |
| Active Outbound Connections | Active connections | 54.55 | 67.00 | 69.00 | 54.82 | 52.76 |
| Idle Outbound Connections | Idle connections | 77.95 | 105.00 | 150.00 | 66.18 | 87.76 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Connection Pool Summary | Max | 200.00 | 200.00 | 200.00 | 200.00 | 200.00 |
| Pool Utilization (%) | Pool utilization | 27.3% | 33.5% | 34.5% | 27.4% | 26.4% |

### blocking-zgc

- service: `bff-blocking`, pool size: 200, VUs: 200, sustain: 8m
- JAVA_OPTS: `-XX:+UseZGC -Xms1536m -Xmx1536m -Xlog:gc*:file=/results/20261229-194819/blocking-zgc/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- GC log: pauses=1154, pause_total_ms=29.16, pause_avg_ms=0.025, pause_p99_ms=0.055, pause_max_ms=0.31, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=82, zgc_minor_cycles=248, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 19.61 | 19.65 | 19.66 | 19.59 | 19.64 |
| HTTP Request Latency (percentiles) | p90 | 21.88 | 21.94 | 21.96 | 21.84 | 21.92 |
| HTTP Request Latency (percentiles) | p95 | 22.17 | 22.23 | 22.25 | 22.12 | 22.21 |
| HTTP Request Latency (percentiles) | p99 | 23.89 | 25.79 | 26.01 | 22.35 | 25.36 |
| HTTP Requests/sec (throughput) | req/s | 2,615.98 | 2,784.84 | 2,789.40 | 2,605.15 | 2,594.67 |
| Process CPU Usage | CPU | 55.1% | 59.1% | 60.7% | 54.0% | 55.9% |
| JVM Heap Memory Used by Pool | ZGC Old Generation | 43.8 MB | 54.0 MB | 56.0 MB | 43.5 MB | 43.6 MB |
| JVM Heap Memory Used by Pool | ZGC Young Generation | 675.2 MB | 1,282.0 MB | 1,370.0 MB | 722.5 MB | 601.9 MB |
| JVM Non-Heap Memory | Metaspace | 41.9 MB | 42.1 MB | 42.1 MB | 41.7 MB | 42.1 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.4 MB | 4.4 MB | 4.4 MB | 4.4 MB | 4.4 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 10.2 MB | 10.6 MB | 10.6 MB | 9.6 MB | 10.6 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 6.1 MB | 6.3 MB | 6.3 MB | 5.9 MB | 6.3 MB |
| GC Avg Pause Duration (ms/event) | ZGC Major Pauses avg pause | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| GC Avg Pause Duration (ms/event) | ZGC Minor Pauses avg pause | 0.00 | 0.03 | 0.03 | 0.00 | 0.00 |
| GC Count Rate (events/sec) | ZGC Major Pauses | 0.80 | 1.00 | 1.00 | 0.79 | 0.82 |
| GC Count Rate (events/sec) | ZGC Minor Pauses | 1.46 | 1.60 | 1.68 | 1.42 | 1.49 |
| Allocation Rate (Eden) | Allocated/s | 773.6 MB/s | 836.3 MB/s | 859.9 MB/s | 768.2 MB/s | 769.0 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 0.9 MB/s | 1.5 MB/s | 1.6 MB/s | 0.9 MB/s | 0.9 MB/s |
| Eden Space (Used vs Max) | ZGC Young Generation used | 675.2 MB | 1,282.0 MB | 1,370.0 MB | 722.5 MB | 601.9 MB |
| Eden Space (Used vs Max) | Eden max | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB |
| Old Gen (Used vs Max) | ZGC Old Generation used | 43.8 MB | 54.0 MB | 56.0 MB | 43.5 MB | 43.6 MB |
| Old Gen (Used vs Max) | Old Gen max | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB |
| Thread Count | Live threads | 151.40 | 169.00 | 169.00 | 131.21 | 169.00 |
| Thread Count | Daemon threads | 6.00 | 6.00 | 6.00 | 6.00 | 6.00 |
| Total Heap Used vs Max | Heap used | 719.0 MB | 1,326.0 MB | 1,412.0 MB | 766.0 MB | 645.5 MB |
| Total Heap Used vs Max | Heap max | 3,072.0 MB | 3,072.0 MB | 3,072.0 MB | 3,072.0 MB | 3,072.0 MB |
| Active Outbound Connections | Active connections | 56.09 | 67.00 | 72.00 | 56.85 | 55.29 |
| Idle Outbound Connections | Idle connections | 64.35 | 94.00 | 101.00 | 47.15 | 81.09 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Connection Pool Summary | Max | 200.00 | 200.00 | 200.00 | 200.00 | 200.00 |
| Pool Utilization (%) | Pool utilization | 28.0% | 33.5% | 36.0% | 28.4% | 27.6% |

### reactive-parallelgc-default

- service: `bff-reactive`, pool size: 200, VUs: 200, sustain: 8m
- JAVA_OPTS: `-XX:+UseParallelGC -Xms1536m -Xmx1536m -Xlog:gc*:file=/results/20261229-194819/reactive-parallelgc-default/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- GC log: pauses=363, pause_total_ms=773.12, pause_avg_ms=2.13, pause_p99_ms=4.343, pause_max_ms=45.191, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=0, zgc_minor_cycles=0, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 19.61 | 19.63 | 19.78 | 19.61 | 19.63 |
| HTTP Request Latency (percentiles) | p90 | 21.88 | 21.91 | 22.18 | 21.87 | 21.92 |
| HTTP Request Latency (percentiles) | p95 | 22.19 | 22.20 | 24.15 | 22.15 | 22.29 |
| HTTP Request Latency (percentiles) | p99 | 23.45 | 25.13 | 30.25 | 23.17 | 24.89 |
| HTTP Requests/sec (throughput) | req/s | 2,619.10 | 2,773.00 | 2,792.64 | 2,600.73 | 2,607.94 |
| Process CPU Usage | CPU | 52.1% | 54.7% | 62.9% | 52.6% | 53.3% |
| JVM Heap Memory Used by Pool | PS Eden Space | 263.0 MB | 481.3 MB | 507.0 MB | 266.6 MB | 261.4 MB |
| JVM Heap Memory Used by Pool | PS Old Gen | 21.1 MB | 22.8 MB | 24.7 MB | 18.7 MB | 22.7 MB |
| JVM Heap Memory Used by Pool | PS Survivor Space | 1.1 MB | 1.3 MB | 2.0 MB | 1.1 MB | 1.1 MB |
| JVM Non-Heap Memory | Metaspace | 42.1 MB | 42.2 MB | 42.2 MB | 41.9 MB | 42.2 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.6 MB | 4.6 MB | 4.6 MB | 4.6 MB | 4.6 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 15.0 MB | 15.5 MB | 15.6 MB | 14.4 MB | 15.4 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 6.1 MB | 6.4 MB | 6.4 MB | 5.9 MB | 6.3 MB |
| GC Avg Pause Duration (ms/event) | PS Scavenge avg pause | 1.75 | 2.11 | 2.43 | 1.78 | 1.80 |
| GC Count Rate (events/sec) | PS MarkSweep | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| GC Count Rate (events/sec) | PS Scavenge | 0.71 | 0.76 | 0.76 | 0.71 | 0.71 |
| Allocation Rate (Eden) | Allocated/s | 361.6 MB/s | 386.7 MB/s | 386.8 MB/s | 359.3 MB/s | 359.9 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 0.0 MB/s | 0.1 MB/s | 0.2 MB/s | 0.0 MB/s | 0.0 MB/s |
| Eden Space (Used vs Max) | PS Eden Space used | 263.0 MB | 481.3 MB | 507.0 MB | 266.6 MB | 261.4 MB |
| Eden Space (Used vs Max) | Eden max | 508.7 MB | 509.0 MB | 509.0 MB | 508.3 MB | 508.7 MB |
| Survivor Space (Used vs Max) | PS Survivor Space used | 1.1 MB | 1.3 MB | 2.0 MB | 1.1 MB | 1.1 MB |
| Survivor Space (Used vs Max) | Survivor max | 1.7 MB | 2.5 MB | 3.0 MB | 1.9 MB | 1.6 MB |
| Old Gen (Used vs Max) | PS Old Gen used | 21.1 MB | 22.8 MB | 24.7 MB | 18.7 MB | 22.7 MB |
| Old Gen (Used vs Max) | Old Gen max | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB | 1,024.0 MB |
| Thread Count | Live threads | 14.00 | 14.00 | 14.00 | 14.00 | 14.00 |
| Thread Count | Daemon threads | 12.00 | 12.00 | 12.00 | 12.00 | 12.00 |
| Total Heap Used vs Max | Heap used | 285.2 MB | 503.8 MB | 529.9 MB | 286.4 MB | 285.1 MB |
| Total Heap Used vs Max | Heap max | 1,534.3 MB | 1,534.5 MB | 1,534.5 MB | 1,534.2 MB | 1,534.3 MB |
| Active Outbound Connections | Active connections | 56.38 | 67.00 | 74.00 | 55.94 | 54.82 |
| Idle Outbound Connections | Idle connections | 81.54 | 102.00 | 125.00 | 74.15 | 93.55 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Connection Pool Summary | Max | 200.00 | 200.00 | 200.00 | 200.00 | 200.00 |
| Pool Utilization (%) | Pool utilization | 28.2% | 33.5% | 37.0% | 28.0% | 27.4% |

### reactive-parallelgc-tuned

- service: `bff-reactive`, pool size: 200, VUs: 200, sustain: 8m
- JAVA_OPTS: `-XX:+UseParallelGC -XX:MaxGCPauseMillis=200 -XX:GCTimeRatio=9 -XX:SurvivorRatio=4 -XX:ParallelGCThreads=2 -XX:NewSize=650m -XX:MaxNewSize=750m -XX:-UseAdaptiveSizePolicy -XX:MaxHeapFreeRatio=100 -Xms1536m -Xmx1536m -Xlog:gc*:file=/results/20261229-194819/reactive-parallelgc-tuned/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- GC log: pauses=424, pause_total_ms=889.62, pause_avg_ms=2.098, pause_p99_ms=4.308, pause_max_ms=8.507, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=0, zgc_minor_cycles=0, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 19.63 | 19.64 | 19.65 | 19.62 | 19.63 |
| HTTP Request Latency (percentiles) | p90 | 21.91 | 21.94 | 21.95 | 21.90 | 21.91 |
| HTTP Request Latency (percentiles) | p95 | 22.19 | 22.22 | 22.24 | 22.18 | 22.20 |
| HTTP Request Latency (percentiles) | p99 | 24.94 | 25.97 | 26.20 | 24.63 | 25.18 |
| HTTP Requests/sec (throughput) | req/s | 2,597.53 | 2,752.13 | 2,763.49 | 2,588.66 | 2,594.25 |
| Process CPU Usage | CPU | 54.2% | 55.9% | 56.8% | 54.6% | 53.5% |
| JVM Heap Memory Used by Pool | PS Eden Space | 224.0 MB | 408.7 MB | 433.5 MB | 223.7 MB | 215.6 MB |
| JVM Heap Memory Used by Pool | PS Old Gen | 17.8 MB | 18.3 MB | 18.4 MB | 17.4 MB | 18.2 MB |
| JVM Heap Memory Used by Pool | PS Survivor Space | 1.2 MB | 1.4 MB | 1.6 MB | 1.2 MB | 1.1 MB |
| JVM Non-Heap Memory | Metaspace | 42.1 MB | 42.2 MB | 42.2 MB | 41.9 MB | 42.2 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.5 MB | 4.5 MB | 4.5 MB | 4.5 MB | 4.5 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 14.8 MB | 15.4 MB | 15.4 MB | 14.3 MB | 15.3 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 6.0 MB | 6.1 MB | 6.2 MB | 5.8 MB | 6.1 MB |
| GC Avg Pause Duration (ms/event) | PS Scavenge avg pause | 1.84 | 2.05 | 3.17 | 1.86 | 1.82 |
| GC Count Rate (events/sec) | PS MarkSweep | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| GC Count Rate (events/sec) | PS Scavenge | 0.83 | 0.88 | 0.90 | 0.82 | 0.83 |
| Allocation Rate (Eden) | Allocated/s | 358.4 MB/s | 381.9 MB/s | 390.6 MB/s | 356.4 MB/s | 358.2 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 0.0 MB/s | 0.0 MB/s | 0.1 MB/s | 0.0 MB/s | 0.0 MB/s |
| Eden Space (Used vs Max) | PS Eden Space used | 224.0 MB | 408.7 MB | 433.5 MB | 223.7 MB | 215.6 MB |
| Eden Space (Used vs Max) | Eden max | 434.0 MB | 434.0 MB | 434.0 MB | 434.0 MB | 434.0 MB |
| Survivor Space (Used vs Max) | PS Survivor Space used | 1.2 MB | 1.4 MB | 1.6 MB | 1.2 MB | 1.1 MB |
| Survivor Space (Used vs Max) | Survivor max | 108.0 MB | 108.0 MB | 108.0 MB | 108.0 MB | 108.0 MB |
| Old Gen (Used vs Max) | PS Old Gen used | 17.8 MB | 18.3 MB | 18.4 MB | 17.4 MB | 18.2 MB |
| Old Gen (Used vs Max) | Old Gen max | 886.0 MB | 886.0 MB | 886.0 MB | 886.0 MB | 886.0 MB |
| Thread Count | Live threads | 14.00 | 14.00 | 14.00 | 14.00 | 14.00 |
| Thread Count | Daemon threads | 12.00 | 12.00 | 12.00 | 12.00 | 12.00 |
| Total Heap Used vs Max | Heap used | 243.0 MB | 427.9 MB | 452.4 MB | 242.2 MB | 235.0 MB |
| Total Heap Used vs Max | Heap max | 1,428.0 MB | 1,428.0 MB | 1,428.0 MB | 1,428.0 MB | 1,428.0 MB |
| Active Outbound Connections | Active connections | 53.70 | 68.00 | 74.00 | 54.39 | 54.21 |
| Idle Outbound Connections | Idle connections | 87.23 | 114.00 | 156.00 | 70.70 | 100.12 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.01 | 0.00 | 1.00 | 0.03 | 0.00 |
| Connection Pool Summary | Max | 200.00 | 200.00 | 200.00 | 200.00 | 200.00 |
| Pool Utilization (%) | Pool utilization | 26.9% | 34.0% | 37.0% | 27.2% | 27.1% |

### reactive-zgc

- service: `bff-reactive`, pool size: 200, VUs: 200, sustain: 8m
- JAVA_OPTS: `-XX:+UseZGC -Xms1536m -Xmx1536m -Xlog:gc*:file=/results/20261229-194819/reactive-zgc/gc.log:time,uptime,level,tags:filecount=5,filesize=10m`
- GC log: pauses=779, pause_total_ms=19.64, pause_avg_ms=0.025, pause_p99_ms=0.049, pause_max_ms=0.162, full_gcs=0, full_gc_max_ms=0, zgc_major_cycles=94, zgc_minor_cycles=103, allocation_stalls=0, allocation_stall_max_ms=0

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| HTTP Request Latency (percentiles) | p50 | 19.61 | 19.63 | 19.64 | 19.60 | 19.61 |
| HTTP Request Latency (percentiles) | p90 | 21.88 | 21.91 | 21.92 | 21.86 | 21.88 |
| HTTP Request Latency (percentiles) | p95 | 22.16 | 22.19 | 22.21 | 22.15 | 22.16 |
| HTTP Request Latency (percentiles) | p99 | 23.50 | 25.15 | 25.68 | 22.91 | 23.66 |
| HTTP Requests/sec (throughput) | req/s | 2,608.19 | 2,762.64 | 2,774.04 | 2,589.42 | 2,626.32 |
| Process CPU Usage | CPU | 56.9% | 59.1% | 60.4% | 57.3% | 55.7% |
| JVM Heap Memory Used by Pool | ZGC Old Generation | 32.9 MB | 38.0 MB | 38.0 MB | 33.6 MB | 32.0 MB |
| JVM Heap Memory Used by Pool | ZGC Young Generation | 618.1 MB | 1,192.0 MB | 1,408.0 MB | 618.5 MB | 667.9 MB |
| JVM Non-Heap Memory | Metaspace | 42.1 MB | 42.2 MB | 42.2 MB | 41.9 MB | 42.2 MB |
| JVM Non-Heap Memory | Compressed Class Space | 4.5 MB | 4.5 MB | 4.5 MB | 4.5 MB | 4.5 MB |
| JVM Non-Heap Memory | CodeHeap profiled | 10.1 MB | 10.4 MB | 10.5 MB | 9.7 MB | 10.4 MB |
| JVM Non-Heap Memory | CodeHeap non-profiled | 6.6 MB | 6.8 MB | 6.9 MB | 6.5 MB | 6.8 MB |
| GC Avg Pause Duration (ms/event) | ZGC Major Pauses avg pause | 0.01 | 0.05 | 0.07 | 0.01 | 0.02 |
| GC Avg Pause Duration (ms/event) | ZGC Minor Pauses avg pause | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| GC Count Rate (events/sec) | ZGC Major Pauses | 0.91 | 1.17 | 1.20 | 0.93 | 1.00 |
| GC Count Rate (events/sec) | ZGC Minor Pauses | 0.61 | 0.72 | 0.84 | 0.61 | 0.59 |
| Allocation Rate (Eden) | Allocated/s | 433.0 MB/s | 472.9 MB/s | 506.0 MB/s | 430.8 MB/s | 435.4 MB/s |
| Promotion Rate (Old Gen) | Promoted/s | 0.3 MB/s | 0.7 MB/s | 0.8 MB/s | 0.4 MB/s | 0.3 MB/s |
| Eden Space (Used vs Max) | ZGC Young Generation used | 618.1 MB | 1,192.0 MB | 1,408.0 MB | 618.5 MB | 667.9 MB |
| Eden Space (Used vs Max) | Eden max | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB |
| Old Gen (Used vs Max) | ZGC Old Generation used | 32.9 MB | 38.0 MB | 38.0 MB | 33.6 MB | 32.0 MB |
| Old Gen (Used vs Max) | Old Gen max | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB | 1,536.0 MB |
| Thread Count | Live threads | 14.00 | 14.00 | 14.00 | 14.00 | 14.00 |
| Thread Count | Daemon threads | 12.00 | 12.00 | 12.00 | 12.00 | 12.00 |
| Total Heap Used vs Max | Heap used | 651.0 MB | 1,218.0 MB | 1,440.0 MB | 652.1 MB | 699.9 MB |
| Total Heap Used vs Max | Heap max | 3,072.0 MB | 3,072.0 MB | 3,072.0 MB | 3,072.0 MB | 3,072.0 MB |
| Active Outbound Connections | Active connections | 57.73 | 69.00 | 74.00 | 56.71 | 56.91 |
| Idle Outbound Connections | Idle connections | 80.08 | 94.00 | 97.00 | 77.71 | 83.97 |
| Pending Outbound Requests (Connection Queue) | Pending requests | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Connection Pool Summary | Max | 200.00 | 200.00 | 200.00 | 200.00 | 200.00 |
| Pool Utilization (%) | Pool utilization | 28.9% | 34.5% | 37.0% | 28.4% | 28.5% |

### golang

- service: `bff-golang`, pool size: 200, VUs: 200, sustain: 8m

| dashboard panel | series | avg | p95 | max | first third | last third |
|---|---|---|---|---|---|---|
| Golang Request Latency (percentiles) | p50 | 22.16 | 22.25 | 22.26 | 22.22 | 22.14 |
| Golang Request Latency (percentiles) | p90 | 24.48 | 24.55 | 24.57 | 24.52 | 24.47 |
| Golang Request Latency (percentiles) | p95 | 24.77 | 24.84 | 24.86 | 24.81 | 24.76 |
| Golang Request Latency (percentiles) | p99 | 25.88 | 28.34 | 28.78 | 27.28 | 25.38 |
| Go Throughput | req/s | 2,596.13 | 2,749.75 | 2,767.29 | 2,550.47 | 2,605.92 |
| Go CPU Usage (share of 2 CPUs) | CPU | 54.4% | 57.9% | 59.8% | 55.3% | 53.5% |
| Go Allocation Rate | Allocated/s | 539.0 MB/s | 570.8 MB/s | 574.4 MB/s | 529.6 MB/s | 541.0 MB/s |
| Go Heap | Heap in use | 8.8 MB | 11.1 MB | 12.2 MB | 8.7 MB | 9.1 MB |
| Go Heap | Next GC target | 10.9 MB | 12.1 MB | 12.8 MB | 10.7 MB | 11.2 MB |
| Go GC Avg Pause Duration (ms/event) | avg pause | 0.04 | 0.05 | 0.06 | 0.05 | 0.04 |
| Go GC Count Rate | GC/s | 112.69 | 119.60 | 125.91 | 111.73 | 111.59 |
| Go Goroutines | goroutines | 513.95 | 552.00 | 581.00 | 515.62 | 521.50 |
