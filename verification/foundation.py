"""Record every selected upstream path and the LAB counterpart digest."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import subprocess
import sys
tag = "372698938112e7d95bab4fa597d833ecdc0d05e2"
root = Path(__file__).resolve().parents[1]
checkout = Path(sys.argv[1]).resolve()
def git(*argv):
    return subprocess.check_output(["git", "-C", str(checkout), *argv])
entries = []
prefixes = ["android", "sdk/desktop-panel-v1", "tools/drivedeck-companion/shared",
            "tools/logdiag_rules.json", "tools/logdiag_cases", "LICENSE", ".gitignore", ".gitattributes"]
for entry in git("ls-tree","-r","-z",tag,"--",*prefixes).split(b'\0'):
    if not entry:
        continue
    meta, filename = entry.split(b'\t',1)
    mode, kind, sha = meta.decode().split()
    name = filename.decode()
    before = sha256(git('cat-file',kind,sha)).hexdigest()
    path = root / name
    after = sha256(path.read_bytes()).hexdigest() if path.is_file() else '-'
    status = 'retired' if after=='-' else 'retained' if before==after else 'adapted'
    entries.append((status,before,after,name))
report = 'status\tupstream_sha256\tlab_sha256\tpath\n'+''.join('\t'.join(row)+'\n' for row in entries)
if '--check' in sys.argv:
    if report != (root/'verification/foundation.tsv').read_text():
        sys.exit('LAB comparison does not match reviewed paths')
else:
    (root/'verification/foundation.tsv').write_text(report)
print(tag,dict(Counter(row[0] for row in entries)))
