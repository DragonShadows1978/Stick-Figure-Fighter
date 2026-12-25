"""PS5_I: build Current (2ac8a88) under /tmp/ps5i/current from `git show` blobs plus gitignored inputs copied from ps2."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

PS2 = Path('/home/vader/Stick Figure Fighter/WorkTree/sff_wt_ps2')
DEST = Path('/tmp/ps5i/current')
REV = '2ac8a88'
SKIP = ('artifacts/', 'logs/', 'research/', 'orders/')
INPUTS = ('checkpoints', 'rde_data', 'replays')
ASSET_DIRS = ('Art_Assets', 'Full_Assets')


def show(path):
    return subprocess.run(['git', '-C', str(PS2), 'show', f'{REV}:{path}'], check=True, capture_output=True).stdout


def walk(prefix=''):
    listing = show(prefix).decode().splitlines()
    assert listing[0].startswith('tree '), listing[0]
    for name in listing[2:]:
        if not name:
            continue
        path = prefix + name
        if path in SKIP:
            continue
        if name.endswith('/'):
            yield from walk(path)
        else:
            yield path


def main():
    assert not DEST.exists(), DEST
    DEST.mkdir(parents=True)
    tracked = {}
    for path in walk():
        blob = show(path)
        target = DEST / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(blob)
        tracked[path] = sha256(blob).hexdigest()
    copied = {}
    for root in INPUTS:
        for src in sorted((PS2 / root).rglob('*')):
            if src.is_file() and '__pycache__' not in src.parts:
                rel = str(src.relative_to(PS2))
                target = DEST / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, target)
                copied[rel] = sha256(src.read_bytes()).hexdigest()
    for root in ASSET_DIRS:
        for src in sorted((PS2 / root).rglob('*')):
            rel = str(src.relative_to(PS2))
            if src.is_file() and rel not in tracked:
                target = DEST / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, target)
                copied[rel] = sha256(src.read_bytes()).hexdigest()
    record = dict(rev=REV, dest=str(DEST), tracked_files=len(tracked), copied_inputs=len(copied),
                  skipped_trees=SKIP, tracked=tracked, copied=copied)
    out = Path(sys.argv[1])
    with out.open('x') as f:
        json.dump(record, f, indent=1)
    print('CURRENT', REV, 'tracked', len(tracked), 'copied inputs', len(copied))


if __name__ == '__main__':
    main()
