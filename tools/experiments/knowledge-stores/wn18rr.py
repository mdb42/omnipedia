"""WN18RR (Dettmers et al., 2018), downloaded once into the system temp folder and checked by hash.

Source: the archive WN18RR.tar.gz in the authors' repository github.com/TimDettmers/ConvE, pinned to commit
bc288dd3ae305a9ebd4a216b7629d5f3531aab45 ("Uploaded correct WN18RR version", 22 August 2017). SHA-256 of
the archive: SHA256 below. It holds train.txt, valid.txt and test.txt, one tab-separated triple
(head synset, relation, tail synset) per line: 86,835 + 3,034 + 3,134 = 93,003 triples, 11 relations.

    import wn18rr
    d = wn18rr.load()          # {'train', 'valid', 'test': int arrays (n, 3); 'entities', 'relations': lists}

Entity and relation ids are assigned in sorted order of their names over all three splits, so they do not
depend on file order. Standard library and NumPy.
"""
import hashlib
import io
import tarfile
import tempfile
import urllib.request
from pathlib import Path

import numpy as np

URL = 'https://github.com/TimDettmers/ConvE/raw/bc288dd3ae305a9ebd4a216b7629d5f3531aab45/WN18RR.tar.gz'
SHA256 = '1eb9152f804c140d163462c0d49f65e5a0b30ab5fbb375c5e3353c11a6249060'
CACHE = Path(tempfile.gettempdir()) / 'kge-data' / 'WN18RR.tar.gz'


def fetch():
    if not CACHE.exists():
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0 (research-reader)'})
        data = urllib.request.urlopen(req, timeout=120).read()
        CACHE.write_bytes(data)
    data = CACHE.read_bytes()
    got = hashlib.sha256(data).hexdigest()
    assert got == SHA256, f'WN18RR archive hash {got} != {SHA256}'
    return data


def load():
    data = fetch()
    raw = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as tar:
        for split in ('train', 'valid', 'test'):
            text = tar.extractfile(f'{split}.txt').read().decode('utf-8')
            raw[split] = [tuple(line.split('\t')) for line in text.splitlines() if line.strip()]
    entities = sorted({x for rows in raw.values() for h, _, t in rows for x in (h, t)})
    relations = sorted({r for rows in raw.values() for _, r, _ in rows})
    ei = {e: i for i, e in enumerate(entities)}
    ri = {r: i for i, r in enumerate(relations)}
    out = {'entities': entities, 'relations': relations}
    for split, rows in raw.items():
        out[split] = np.array([(ei[h], ri[r], ei[t]) for h, r, t in rows], dtype=np.int64)
    return out


if __name__ == '__main__':
    d = load()
    print(len(d['entities']), 'entities', len(d['relations']), 'relations',
          {s: len(d[s]) for s in ('train', 'valid', 'test')})
