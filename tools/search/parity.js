// Runs the browser's search code (app/static/js/search-core.js) under Node.
// Usage: node tools/search/parity.js INDEX.json QUERIES.json [RANKED.json]  -> prints JSON
//   {results: {query: [[slug, score], ...]},          the instant results (top 8)
//    groups:  {query: [[doc, [[landing, more], ...]], ...]},   those results grouped for display
//    given:   {key: grouping}}     the grouping of each list in RANKED.json
//                                  ({key: {docs: [doc, ...], keep: [doc, ...]}}, keep: title matches)
const fs = require('fs');
const path = require('path');
const { Index } = require(path.join(__dirname, '..', '..', 'app', 'static', 'js', 'search-core.js'));
const index = new Index(JSON.parse(fs.readFileSync(process.argv[2], 'utf8')));
const queries = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const asList = gs => gs.map(g => [g.hit.doc, g.in.map(c => [c.hit.doc, c.more])]);
const out = { results: {}, groups: {}, given: {} };
for (const q of queries) {
  const hits = index.search(q, 8);
  out.results[q] = hits.map(h => [h.slug, h.score]);
  out.groups[q] = asList(index.group(hits));
}
if (process.argv[4]) {
  const ranked = JSON.parse(fs.readFileSync(process.argv[4], 'utf8'));
  for (const [key, { docs, keep }] of Object.entries(ranked)) {
    const k = new Set(keep);
    out.given[key] = asList(index.group(docs.map(d => ({ doc: d, titleMatch: k.has(d) }))));
  }
}
process.stdout.write(JSON.stringify(out));
