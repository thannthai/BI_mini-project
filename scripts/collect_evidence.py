"""Normalize SQLCMD JSON exports and validate the current TV1 handoff."""
from pathlib import Path
import json
from collections import Counter

root = Path(__file__).resolve().parents[1]
evidence = root / 'evidence'
for name in ('sql_handoff', 'quality_audit'):
    raw = (evidence / f'{name}_raw.json').read_text(encoding='utf-8-sig')
    body = raw[raw.index('{'):raw.rindex('}') + 1]
    value = json.loads(''.join(body.splitlines()))
    (evidence / f'{name}.json').write_text(
        json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

handoff = json.loads((evidence / 'sql_handoff.json').read_text(encoding='utf-8'))
quality = json.loads((evidence / 'quality_audit.json').read_text(encoding='utf-8'))
assert quality.get('audit_version') == '2.0', 'Install sql/12_quality_audit_v2.sql first'
assert {r['rule_code'] for r in quality['checks']} == {'R1','R2','R3','R4','R5','P1','P2'}
assert len([r for r in quality['checks'] if r['rule_code']=='R1']) == 5
assert len([r for r in quality['checks'] if r['rule_code']=='R2']) == 5
r4, = (r for r in quality['checks'] if r['rule_code'] == 'R4')
if r4.get('threshold_mph', 200) == 200:  # Older v2 exports used a fixed 200 mph.
    assert r4['observed'] == 1
assert r4['result'] == ('WARN' if r4['observed'] else 'PASS')
assert all(r['actual_rows'] == r['expected_rows'] for r in handoff['row_counts'])
assert len(handoff['monthly_counts']) == 12
assert all(r['actual_weather'] == r['expected_weather'] and
           r['actual_flights'] == r['expected_flights'] for r in handoff['monthly_counts'])
assert all(r['lset'] == '2014-01-01' and r['cet'] == '2014-01-01'
           and r['last_status_key'] == 2 for r in handoff['checkpoints'])
assert len(handoff['set_differences']) == 4
assert all(r['different_rows'] == 0 for r in handoff['set_differences'])
assert all(r['duplicate_groups'] == 0 for r in handoff['duplicate_keys'])
controls = {r['batch_month']: r for r in handoff['monthly_counts']}
assert len(handoff['demo_new_inserts']) == 12
assert all(r['new_weather'] == controls[r['batch_month']]['expected_weather']
           and r['new_flights'] == controls[r['batch_month']]['expected_flights']
           and r['successful_flows'] == 2 for r in handoff['demo_new_inserts'])
checks = Counter(row['result'] for row in quality['checks'])
assert checks['FAIL'] == 0, checks
print('PASS: five staging counts; 12 months; both checkpoints; no failed quality check.')
print('Quality checks:', dict(checks))
print('WARNs are retained source anomalies; inspect quality_audit.json for coverage.')
