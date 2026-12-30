import http from 'k6/http';
import exec from 'k6/execution';
import { Trend } from 'k6/metrics';

// Raises the request rate in steps, whether or not the service keeps up (open model).
// bench/analyze.py decides which was the last rate the service sustained.
const RATES = (__ENV.RATES || '1000,2000').split(',').map(Number);
const WARMUP = Number(__ENV.WARMUP_SEC || 30);
const STEP = Number(__ENV.STEP_SEC || 45);
const SETTLE = Number(__ENV.SETTLE_SEC || 10); // start of each step, not measured
const TOTAL = WARMUP + STEP * RATES.length;
const URL = `${__ENV.BASE_URL || 'http://localhost:8080'}${__ENV.TARGET_PATH || '/api/data'}`;

// k6's own request times follow the wall clock, which Docker Desktop keeps correcting.
// Scenario progress follows a steady clock, so latency is measured with that instead.
const latencyTrend = new Trend('steady_latency', true);

// k6 only reports per-step numbers for tags that have a threshold; these always pass.
const thresholds = {};
for (const rate of RATES) {
    thresholds[`http_reqs{step:${rate}}`] = ['count>=0'];
    thresholds[`http_req_failed{step:${rate}}`] = ['rate>=0'];
    thresholds[`steady_latency{step:${rate}}`] = ['p(95)>=0'];
}

const stages = [{ duration: `${WARMUP}s`, target: RATES[0] }];
for (const rate of RATES) {
    stages.push({ duration: '0s', target: rate }, { duration: `${STEP}s`, target: rate });
}

export const options = {
    discardResponseBodies: true,
    scenarios: {
        capacity: {
            executor: 'ramping-arrival-rate',
            startRate: Math.min(100, RATES[0]),
            timeUnit: '1s',
            preAllocatedVUs: Math.min(300, Number(__ENV.MAX_VUS || 2000)),
            maxVUs: Number(__ENV.MAX_VUS || 2000),
            stages,
            gracefulStop: '5s',
        },
    },
    thresholds,
    summaryTrendStats: ['avg', 'min', 'med', 'max', 'p(50)', 'p(90)', 'p(95)', 'p(99)'],
};

function currentStep() {
    const elapsed = exec.scenario.progress * TOTAL - WARMUP;
    if (elapsed < 0) return 'warmup';
    const index = Math.min(Math.floor(elapsed / STEP), RATES.length - 1);
    return elapsed - index * STEP < SETTLE ? 'settle' : String(RATES[index]);
}

export default function () {
    const tags = { step: currentStep() };
    const before = exec.scenario.progress;
    http.get(URL, { headers: { Accept: 'application/json' }, timeout: '10s', tags });
    const after = exec.scenario.progress;
    if (after < 1) latencyTrend.add((after - before) * TOTAL * 1000, tags);
}

export function handleSummary(data) {
    const m = data.metrics;
    const values = (name) => (m[name] ? m[name].values : {});
    const latency = (v) => ({
        avg: v.avg || 0, min: v.min || 0, max: v.max || 0,
        p50: v['p(50)'] || 0, p90: v['p(90)'] || 0, p95: v['p(95)'] || 0, p99: v['p(99)'] || 0,
    });
    const total = values('http_reqs').count || 0;
    const failedRate = values('http_req_failed').rate || 0;
    const summary = {
        test_run: {
            scenario: __ENV.SCENARIO_NAME || 'unnamed',
            test_duration_sec: data.state.testRunDurationMs / 1000,
            timestamp: new Date().toISOString(),
        },
        requests: { total, rate_per_sec: values('http_reqs').rate || 0 },
        status_codes: { '2xx': Math.round(total * (1 - failedRate)) },
        errors: { error_rate: failedRate, http_failed_rate: failedRate },
        latency_ms: latency(values('steady_latency')),
        latency_wall_clock_ms: latency(values('http_req_duration')),
        steps: RATES.map((rate) => ({
            rate,
            achieved: (values(`http_reqs{step:${rate}}`).count || 0) / (STEP - SETTLE),
            failed_rate: values(`http_req_failed{step:${rate}}`).rate || 0,
            latency_ms: latency(values(`steady_latency{step:${rate}}`)),
        })),
    };
    const lines = summary.steps.map((s) => `  offered ${s.rate}/s  achieved ${s.achieved.toFixed(0)}/s  ` +
        `p95 ${s.latency_ms.p95.toFixed(1)} ms  failed ${(100 * s.failed_rate).toFixed(2)}%`);
    return {
        stdout: `\nCapacity: ${summary.test_run.scenario}\n${lines.join('\n')}\n`,
        [__ENV.SUMMARY_PATH || `/results/summary-${summary.test_run.scenario}.json`]: JSON.stringify(summary, null, 2),
    };
}
