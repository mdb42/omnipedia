"""The passage chunker moved to app/chunker.py (content store step 4, part 2b: the builder cuts passages for the dense
search vectors on the server, where tools/ is not deployed). This name stays for the tools that import `chunker`
from tools/db: it runs app/chunker.py in this module's own namespace (one set of globals, so patching works, and
reloading too), without importing the app package. __file__ names the real module, whose bytes the loader's and the
dense encoder's version hashes read."""
from pathlib import Path as _Path

_real = _Path(__spec__.origin if __spec__ is not None else __file__).resolve().parents[2] / 'app' / 'chunker.py'
__file__ = str(_real)
exec(compile(_real.read_text(encoding='utf-8'), __file__, 'exec'), globals())
