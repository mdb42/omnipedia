/* Checks the search in app/static/wiki/demos/hnsw-search.js against the NumPy module.
   hnsw_article.py writes the demo's data into the demo file and the expected answers (ids of the three
   nearest found, distance computations, elements evaluated) of tools/experiments/vectors/hnsw.py for 400
   queries, two graphs and five values of ef into data/hnsw-demo-tests.json.
   Run: node tools/experiments/vectors/hnsw_demo_test.js */
'use strict';
var path = require('path');
var demo = require(path.join(__dirname, '..', '..', '..', 'app', 'static', 'wiki', 'demos', 'hnsw-search.js'));
var tests = require(path.join(__dirname, 'data', 'hnsw-demo-tests.json'));
var checked = 0, misses = 0;
// squared distance; a returned point at the nearest distance counts as found (integer queries have ties)
function d2(q, i) { var p = demo.DATA.points[i]; return (p[0] - q[0]) * (p[0] - q[0]) + (p[1] - q[1]) * (p[1] - q[1]); }
Object.keys(tests.cases).forEach(function (key) {
  var name = key.split('|')[0], ef = +key.split('|')[1], want = tests.cases[key];
  tests.queries.forEach(function (q, i) {
    var got = demo.knn(demo.DATA.graphs[name], q, tests.k, ef);
    var ids = got.ids.slice();
    while (ids.length < tests.k) ids.push(-1);
    if (JSON.stringify(ids) !== JSON.stringify(want.ids[i]) || got.dist !== want.dist[i] || got.hops !== want.hops[i]) {
      throw new Error('mismatch: ' + key + ' query ' + i + ' ' + JSON.stringify([ids, got.dist, got.hops, want.ids[i], want.dist[i], want.hops[i]]));
    }
    if (ef === 1 && d2(q, demo.knn(demo.DATA.graphs[name], q, 1, 1).ids[0]) > d2(q, demo.exact(q, 1)[0])) misses++;
    checked++;
  });
});
// the example query of the demo: wrong with ef = 1, right with ef = 3, on the heuristic graph
var g = demo.DATA.graphs.heuristic, q = demo.DATA.query;
if (demo.knn(g, q, 1, 1).ids[0] === demo.exact(q, 1)[0]) throw new Error('example query: ef = 1 should miss');
if (demo.knn(g, q, 1, 3).ids[0] !== demo.exact(q, 1)[0]) throw new Error('example query: ef = 3 should find');
if (misses !== tests.missed_ef1) throw new Error('misses with ef = 1: ' + misses + ', expected ' + tests.missed_ef1);
console.log(checked + ' searches agree with hnsw.py (ids, distance computations, elements evaluated); ' +
            'with k = 1 and ef = 1 a nearest point is missed in ' + misses + ' of 800 searches, as in hnsw.py');
