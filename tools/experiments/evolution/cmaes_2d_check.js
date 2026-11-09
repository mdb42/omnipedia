// Checks that the cma-es-2d demo computes what tools/experiments/evolution/cmaes_2d.py computes.
// Run from the repository root:  node tools/experiments/evolution/cmaes_2d_check.js
// It prints the same summary lines as the Python script; compare them with
//   python tools/experiments/evolution/cmaes_2d.py
var core = require('../../../app/static/wiki/demos/cma-es-2d.js');

function sci(v) {   // Python's '{:.6e}'
  var s = v.toExponential(6), parts = s.split('e');
  var e = parseInt(parts[1], 10);
  return parts[0] + 'e' + (e < 0 ? '-' : '+') + (Math.abs(e) < 10 ? '0' : '') + Math.abs(e);
}
function pad(s, n) { s = String(s); while (s.length < n) s += ' '; return s; }
function lpad(s, n) { s = String(s); while (s.length < n) s = ' ' + s; return s; }

var all = { rankOne: true, rankMu: true, csa: true };
['ellipse', 'rosenbrock', 'sphere'].forEach(function (name) {
  var es = core.create(name, 1, all);
  var first = core.step(es);
  if (name === 'ellipse') {
    console.log('generation 1 samples f:', first.F.map(function (v) { return v.toFixed(3); }).join(' '));
    console.log('m after generation 1:', es.m.map(function (v) { return v.toFixed(4); }).join(' '),
                ' sigma', es.sigma.toFixed(4), ' C', es.C[0][0].toFixed(4), es.C[0][1].toFixed(4), es.C[1][1].toFixed(4));
  }
  for (var g = 2; g <= 60; g++) {
    core.step(es);
    if ([5, 10, 20, 30, 40, 60].indexOf(g) >= 0) {
      console.log(pad(name, 10) + ' g=' + lpad(g, 3) + ' evals=' + lpad(es.evals, 4) + ' f(m)=' + sci(core.fValue(name, es.m)) +
                  ' sigma=' + sci(es.sigma) + ' axis ratio=' + (es.D[0] / es.D[1]).toFixed(4));
    }
  }
  console.log(pad(name, 10) + ' principal axis angle after 60 generations: ' + core.axisAngle(es).toFixed(2) + ' degrees');
});
['ellipse', 'rosenbrock', 'sphere'].forEach(function (name) {
  [{}, { rankOne: false }, { rankMu: false }, { csa: false }].forEach(function (kw) {
    var o = { rankOne: kw.rankOne !== false, rankMu: kw.rankMu !== false, csa: kw.csa !== false };
    var es = core.create(name, 1, o), hit = null;
    for (var g = 1; g <= 2000; g++) {
      core.step(es);
      if (core.fValue(name, es.m) <= 1e-8) { hit = g; break; }
    }
    console.log(pad(name, 10) + ' ' + pad(JSON.stringify(kw), 22) + ' generations to f(m) <= 1e-8: ' + hit);
  });
});
