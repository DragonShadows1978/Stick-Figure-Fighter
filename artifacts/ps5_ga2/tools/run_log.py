"""PS5_G_A2: run a command, write its output, load average and exit code to a new receipt file (Bash write guard is on)."""
import datetime
import os
import subprocess
import sys
from pathlib import Path


def main():
    out = Path(sys.argv[1])
    cmd = sys.argv[2:]
    load = os.getloadavg()
    start = datetime.datetime.now().astimezone().isoformat(timespec='seconds')
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    with out.open('x') as f:
        f.write(f'# command: {" ".join(cmd)}\n# cwd: {os.getcwd()}\n# DISPLAY={os.environ.get("DISPLAY")}\n')
        f.write(f'# start: {start}\n# loadavg before: {load}\n# loadavg after: {os.getloadavg()}\n')
        f.write(proc.stdout)
        f.write(f'# exit code: {proc.returncode}\n')
    print('\n'.join(proc.stdout.splitlines()[-40:]))
    print('EXIT', proc.returncode)
    sys.exit(proc.returncode)


if __name__ == '__main__':
    main()
