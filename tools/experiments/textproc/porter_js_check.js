// Checks the Porter demo's JavaScript port against app/porter.py.
// usage: node porter_js_check.js <porter_words.txt written by porter_stats.py>
// Each line of the file is "word<TAB>stem from app/porter.py".
const fs = require('fs');
const path = require('path');
const porter = require(path.join(__dirname, '..', '..', '..', 'app', 'static', 'wiki', 'demos', 'porter-stemmer.js'));

const lines = fs.readFileSync(process.argv[2], 'utf8').split(/\r?\n/).filter(Boolean);
let bad = 0;
for (const line of lines) {
  const [word, expected] = line.split('\t');
  const got = porter.stem(word);
  if (got !== expected) {
    if (bad < 20) console.log('DIFF', word, expected, got);
    bad++;
  }
}
console.log(`${lines.length} words, ${bad} differ`);
for (const w of ['generalizations', 'hopefulness', 'relational', 'university', 'univers']) {
  const t = porter.trace(w);
  console.log(w, porter.cv(w), 'm =', porter.measure(w), '->', t.stem,
    t.steps.filter(s => s.suffix !== null).map(s => `${s.step}:${s.suffix}:${s.fired ? 'fires' : 'no'}`).join(' '));
}
process.exit(bad ? 1 : 0);
