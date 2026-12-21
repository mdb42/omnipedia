"""Compare app/porter.py with NLTK's PorterStemmer (ORIGINAL_ALGORITHM) on every
word in the wiki, plus Porter's published vocabulary sample if available.
Local only; requires nltk (requirements-dev.txt)."""
import re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
import importlib.util
_spec = importlib.util.spec_from_file_location("porter", ROOT / "app" / "porter.py")
_mod = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_mod)
stem = _mod.stem  # loaded directly, so Flask and the app package are not needed
from nltk.stem import PorterStemmer

ref = PorterStemmer(mode=PorterStemmer.ORIGINAL_ALGORITHM).stem
words = set()
for p in (ROOT / "app" / "content" / "library").glob("*.md"):
    words |= set(re.findall(r"[a-z]+", p.read_text(encoding="utf-8").lower()))
extra = "caresses ponies ties caress cats feed agreed plastered bled motoring sing conflated troubled sized hopping tanned falling hissing fizzed failing filing happy sky relational conditional rational valenci hesitanci digitizer conformabli radicalli differentli vileli analogousli vietnamization predication operator feudalism decisiveness hopefulness callousness formaliti sensitiviti sensibiliti triplicate formative formalize electriciti electrical hopeful goodness revival allowance inference airliner gyroscopic adjustable defensible irritant replacement adjustment dependent adoption homologou communism activate angulariti homologous effective bowdlerize probate rate cease controll roll generalizations oscillators".split()
words |= set(extra)
diff = [(w, stem(w), ref(w)) for w in sorted(words) if stem(w) != ref(w)]
print(f"{len(words)} words compared, {len(diff)} differences")
for d in diff[:30]: print("  ", d)
