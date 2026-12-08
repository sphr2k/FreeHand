import json
from pathlib import Path
import subprocess
import sys

path = Path(sys.argv[1]).resolve()
rule_name = sys.argv[2] if len(sys.argv) > 2 else 'server-open'
if rule_name not in ('server-open', 'copilot-home'):
    sys.exit('Unknown replay rule. File unchanged.')
rule = Path(__file__).with_name(rule_name + '.yml')
cmd = ['npx', '--yes', '--package=@ast-grep/cli@0.51.3', 'ast-grep', 'scan', '-r', str(rule)]
result = subprocess.run([*cmd, '--json=compact', str(path)], capture_output=True, check=True)
matches = json.loads(result.stdout)
if len(matches) != 1:
    sys.exit(f'Expected exactly one {rule_name} match; found {len(matches)}. File unchanged.')
match = matches[0]
data = path.read_bytes()
span = match['replacementOffsets']
updated = data[:span['start']] + match['replacement'].encode() + data[span['end']:]
compile(updated, str(path), 'exec')
path.write_bytes(updated)
