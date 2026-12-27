"""CI check: no committed text names a person's home folder (the repository is public).

Fails on a Windows profile path (`C:\\Users\\<name>`, either slash), a Linux home (`/home/<name>/`) or a macOS home
(`/Users/<name>/`) in any tracked text file, with its line. Placeholders pass: a name in angle brackets, `...`, `me`,
`you`, `name`, `USER`, `$VAR` or `%VAR%`, `runner` (GitHub's), `site` and `LogFiles` (App Service's), `Public`,
`Default`. Write a path to a local tool as an environment variable, `Path.home()`, `~/...` or `<scratchpad>/...`.

    python tools/check_personal_paths.py [--self-test]
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {'...', '…', 'me', 'you', 'name', 'user', 'username', 'runner', 'public', 'default', 'all users',
           'site', 'logfiles'}
PATTERN = re.compile(r'(?<![A-Za-z0-9])[A-Za-z]:[/\\]{1,2}Users[/\\]{1,2}(?P<w>[^/\\\s<>`\'")\]]+)'
                     r'|(?<![A-Za-z0-9._~-])/home/(?P<l>[^/\s<>`\'")\]$]+)/'
                     r'|(?<![A-Za-z0-9._~-])/Users/(?P<m>[^/\s<>`\'")\]$]+)/')


def findings(text):
    for m in PATTERN.finditer(text):
        name = m.group('w') or m.group('l') or m.group('m')
        if name.lower() not in ALLOWED and not name.startswith('$') and not name.startswith('%'):
            yield m.group(0)


def self_test():
    u, h = 'Users', 'home'  # joined at run time, so this file passes its own scan
    bad = [f'C:/{u}/alice/venv', f'C:\\{u}\\bob\\x', f'C:\\\\{u}\\\\carol\\\\x', f'run /{h}/dave/venvs/x',
           f'"/{u}/erin/x"']
    good = ['C:/Users/.../rag-venv', r'C:\Users\me\Downloads', 'C:/Users/<name>/x', '/home/runner/work/',
            'https://matplotlib.org/stable/users/explain/', 'example.com/Users/x/', '$HOME/x', '~/venvs/x',
            r'C:\Users\%USERNAME%\x', '/home/$USER/x']
    assert all(list(findings(t)) for t in bad), [t for t in bad if not list(findings(t))]
    assert not any(list(findings(t)) for t in good), [t for t in good if list(findings(t))]
    print('self-test passed')


def main(argv):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if '--self-test' in argv:
        self_test()
        return 0
    files = subprocess.run(['git', 'ls-files', '-z'], cwd=ROOT, capture_output=True, check=True).stdout.split(b'\0')
    found = 0
    for f in filter(None, files):
        path = ROOT / f.decode('utf-8')
        try:
            data = path.read_bytes()
        except OSError:
            continue
        if b'\0' in data[:8192]:
            continue  # binary
        text = data.decode('utf-8', errors='replace')
        for i, line in enumerate(text.splitlines(), 1):
            for hit in findings(line):
                print(f'{f.decode()}:{i}: home folder path: {hit}')
                found += 1
    print(f'{len(files) - 1} tracked files: {found} home folder paths')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
