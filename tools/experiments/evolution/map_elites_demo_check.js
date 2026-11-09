/* Checks the MAP-Elites arm demo (app/static/wiki/demos/map-elites-arm.js) against the article:
   the worked configuration, and medians [Q1, Q3] over 30 seeds after 100,000 evaluations, to
   compare with the numpy results of map_elites.py. Run: node map_elites_demo_check.js [path to demo js] */
const path = require('path');
const api = require(process.argv[2] ? path.resolve(process.argv[2]) :
  path.join(__dirname, '..', '..', '..', 'app', 'static', 'wiki', 'demos', 'map-elites-arm.js'));
const y = []; for (let k = 0; k < 12; k++) y.push(k % 2 ? -0.3 : 0.3);
const e = api.evaluate(api.anglesToGenotype(y));
console.log('worked', e.bx.toFixed(4), e.by.toFixed(4), e.q.toFixed(4));
function med(a){a=a.slice().sort((p,q)=>p-q);const n=a.length;return (a[(n-1)>>1]+a[n>>1])/2;}
function pct(a,p){a=a.slice().sort((x,z)=>x-z);const h=(a.length-1)*p, lo=Math.floor(h);return a[lo]+(a[Math.min(lo+1,a.length-1)]-a[lo])*(h-lo);}
for (const m of ['map-elites','ga','random']) {
  const cov=[], qd=[], best=[];
  for (let s = 1; s <= 30; s++) { const r = api.newRun(m, s); const st = api.runTo(r, 100000); cov.push(st.coverage); qd.push(st.qd); best.push(st.best); }
  console.log(m, 'coverage', med(cov).toFixed(4), '[', pct(cov,.25).toFixed(4), pct(cov,.75).toFixed(4), '] qd', med(qd).toFixed(0), '[',pct(qd,.25).toFixed(0), pct(qd,.75).toFixed(0),'] best', med(best).toFixed(4));
}
