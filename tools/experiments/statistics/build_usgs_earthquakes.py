"""Build data/usgs-m6-1975-2024.csv, the earthquake catalog of the library article `poisson-processes`.

Source: the U.S. Geological Survey's Comprehensive Catalog (ComCat), queried through its public FDSN
event web service on 2026-11-19 (public domain; no personal information):

    https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&starttime=1975-01-01
        &endtime=2025-01-01&minmagnitude=6&orderby=time-asc

The query returned 7,054 events (header plus 7,054 rows; SHA-256 of the raw response on that day
c0b8f4acd9fdfdeb35c988bcfdddd64fa679f45626a62ef366463ac29d61a34d). ComCat revises events (the raw file
carries an `updated` column), so a later download may differ slightly. The derived file written here is
the pinned dataset: the analysis script checks its SHA-256 and never downloads.

Columns kept: id, origin time in whole seconds since 1970-01-01 UTC (epoch), magnitude, latitude and
longitude (two decimals). Only rows with type == 'earthquake' are kept: 6,992 of the 7,054 (the other 62
are 61 nuclear explosions and one other explosion). SHA-256 of the derived file:
34cc541286de1e70e2ae9b7374e6d5be738bb9d49f2e216073a3896e31782997.

Any Python 3 (standard library only). Run from the repository root:

    python tools/experiments/statistics/build_usgs_earthquakes.py [raw.csv]

With a path argument it reads a raw response saved earlier instead of downloading.
"""
import csv
import hashlib
import io
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

URL = ('https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&starttime=1975-01-01'
       '&endtime=2025-01-01&minmagnitude=6&orderby=time-asc')
OUT = Path(__file__).resolve().parent / 'data' / 'usgs-m6-1975-2024.csv'


def raw_text():
    if len(sys.argv) > 1:
        return Path(sys.argv[1]).read_text(encoding='utf-8')
    path = Path(tempfile.gettempdir()) / 'usgs-comcat-m6-1975-2024-raw.csv'
    if not path.exists():
        urllib.request.urlretrieve(URL, path)
    return path.read_text(encoding='utf-8')


def main():
    text = raw_text()
    print('raw SHA-256', hashlib.sha256(text.encode('utf-8')).hexdigest())
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        if r['type'] != 'earthquake':
            continue
        t = datetime.strptime(r['time'][:19], '%Y-%m-%dT%H:%M:%S').replace(tzinfo=timezone.utc)
        rows.append((r['id'], int(t.timestamp()), float(r['mag']),
                     float(r['latitude']), float(r['longitude'])))
    rows.sort(key=lambda x: (x[1], x[0]))
    lines = ['id,epoch,mag,lat,lon']
    lines += [f'{i},{t},{m:.2f},{la:.2f},{lo:.2f}' for i, t, m, la, lo in rows]
    OUT.write_text('\n'.join(lines) + '\n', encoding='ascii', newline='\n')
    print(len(rows), 'events written to', OUT)
    print('derived SHA-256', hashlib.sha256(OUT.read_bytes()).hexdigest())


if __name__ == '__main__':
    main()
