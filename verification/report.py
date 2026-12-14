"""Write path-free test and lint summaries for an existing debug build."""
from collections import Counter
import csv
from pathlib import Path
from xml.etree import ElementTree as ET

here = Path(__file__).resolve().parent
build = here.parent / 'android/app/build'
dest = here / 'results'
dest.mkdir(exist_ok=True)
rows = []
totals = Counter()
fields = ['tests', 'failures', 'errors', 'skipped']
for path in sorted((build / 'test-results/testDebugUnitTest').glob('TEST-*.xml')):
    suite = ET.parse(path).getroot()
    values = {key: int(suite.attrib[key]) for key in fields}
    assert values['tests'] == len(suite.findall('testcase')), path.name
    totals.update(values)
    rows.append([suite.attrib['name'], *values.values()])
if not rows:
    raise SystemExit('Missing unit test results')
issues = ET.parse(build / 'reports/lint-results-debug.xml').findall('issue')
counts = Counter((e.attrib['severity'], e.attrib['id']) for e in issues)
with (dest / 'unit.csv').open('w', newline='') as f:
    writer = csv.writer(f, lineterminator='\n')
    writer.writerow(['suite', *fields])
    writer.writerows(rows)
with (dest / 'lint.csv').open('w', newline='') as f:
    writer = csv.writer(f, lineterminator='\n')
    writer.writerow(['severity', 'id', 'count'])
    for (severity, code), count in sorted(counts.items()):
        writer.writerow([severity, code, count])
print(len(rows), 'suites', dict(totals))
print('Lint', dict(Counter(e.attrib['severity'] for e in issues)))
if totals['errors'] or totals['failures'] or any(k[0] in ('Fatal', 'Error') for k in counts):
    raise SystemExit('Failed checks')
