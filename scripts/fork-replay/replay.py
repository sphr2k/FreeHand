import json
from pathlib import Path
import subprocess
import sys

path = Path(sys.argv[1]).resolve()
rule = Path(__file__).with_name('server-open.yml')
cmd = ['npx', '--yes', '--package=@ast-grep/cli@0.51.3', 'ast-grep', 'scan', '-r', str(rule)]
result = subprocess.run([*cmd, '--json=compact', str(path)], capture_output=True, check=True)
matches = json.loads(result.stdout)
if len(matches) != 1:
    sys.exit(f'Expected exactly one Server.open return; found {len(matches)}. File unchanged.')
match = matches[0]
data = path.read_bytes()
span = match['replacementOffsets']
updated = data[:span['start']] + match['replacement'].encode() + data[span['end']:]
compile(updated, str(path), 'exec')
path.write_bytes(updated)
