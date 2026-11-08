// Runs the browser's search code (app/static/js/search-core.js) under Node.
// Usage: node tools/search/parity.js INDEX.json QUERIES.json  -> prints JSON results
const fs = require('fs');
const path = require('path');
const { Index } = require(path.join(__dirname, '..', '..', 'app', 'static', 'js', 'search-core.js'));
const index = new Index(JSON.parse(fs.readFileSync(process.argv[2], 'utf8')));
const queries = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const out = {};
for (const q of queries) out[q] = index.search(q, 8).map(h => [h.slug, h.score]);
process.stdout.write(JSON.stringify(out));
