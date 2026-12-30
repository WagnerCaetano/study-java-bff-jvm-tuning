const http = require('http');
const cluster = require('cluster');

const PORT = process.env.PORT || 8081;
const LATENCY_MS = 20;
const PART_DELAY_MS = {
    '/api/part/1': () => 50,
    '/api/part/2': () => 100,
    '/api/part/3': () => (Math.random() < 0.005 ? 2000 : 250 + Math.random() * 200),
};

// Pre-generate a ~50KB JSON payload at startup
function generatePayload() {
    const items = [];
    for (let i = 0; i < 150; i++) {
        items.push({
            id: i,
            name: `item-${i}-` + 'x'.repeat(10),
            description: `Description for item ${i}`,
            category: `category-${i % 20}`,
            tags: [`tag-${i % 50}`, `group-${i % 30}`],
            status: ['active', 'inactive', 'pending', 'archived'][i % 4],
            value: Math.random() * 10000,
            metadata: {
                created: new Date(Date.now() - Math.random() * 86400000 * 365).toISOString(),
                updated: new Date().toISOString(),
                version: `v${Math.floor(Math.random() * 10)}.${Math.floor(Math.random() * 100)}`,
                source: `source-${i % 15}`,
                region: ['us-east', 'us-west', 'eu-west', 'eu-central', 'ap-south'][i % 5]
            }
        });
    }
    return JSON.stringify({ data: items, total: items.length, timestamp: new Date().toISOString() });
}

const payload = Buffer.from(generatePayload());
const payloadSize = payload.length;
console.log(`Payload generated: ${payloadSize} bytes (~${(payloadSize / 1024).toFixed(1)} KB)`);

const server = http.createServer((req, res) => {
    // Health check endpoint
    if (req.url === '/health' && req.method === 'GET') {
        res.writeHead(200, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ status: 'UP' }));
        return;
    }

    // Main data endpoint
    if (req.url === '/api/data' && req.method === 'GET') {
        setTimeout(() => {
            res.writeHead(200, {
                'Content-Type': 'application/json',
                'Content-Length': payloadSize,
                'X-Payload-Size': payloadSize
            });
            res.end(payload);
        }, LATENCY_MS);
        return;
    }

    // Parts of a slow page: called in sequence they take 400-600 ms in total.
    // 0.5% of part 3 calls hang for 2 s, beyond the BFF's 900 ms timeout.
    const part = req.method === 'GET' && PART_DELAY_MS[req.url];
    if (part) {
        setTimeout(() => {
            res.writeHead(200, { 'Content-Type': 'application/json', 'Content-Length': payloadSize });
            res.end(payload);
        }, part());
        return;
    }

    // 404 for everything else
    res.writeHead(404, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ error: 'Not Found' }));
});

// One process handles the normal scenarios; capacity tests need more than one CPU core.
const WORKERS = Number(process.env.MOCK_WORKERS || 1);
if (WORKERS > 1 && cluster.isPrimary) {
    for (let i = 0; i < WORKERS; i++) cluster.fork();
} else server.listen(PORT, '0.0.0.0', () => {
    console.log(`Mock Backend listening on port ${PORT}`);
    console.log(`  GET /api/data  -> ${payloadSize} bytes with ${LATENCY_MS}ms delay`);
    console.log(`  GET /health    -> health check`);
});
