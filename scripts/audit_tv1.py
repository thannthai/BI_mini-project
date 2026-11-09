"""Read saved SSIS packages and source CSVs; never edit package XML or data."""
from pathlib import Path
from collections import Counter
import csv
import hashlib
import json
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
DTS = 'www.microsoft.com/SqlServer/Dts'

def local(tag):
    return tag.rsplit('}', 1)[-1]

def attrs(element):
    return {local(k): v for k, v in element.attrib.items()}

def endpoint(value, kind):
    return value.split('.' + kind + '[', 1)[0].rsplit('\\', 1)[-1]

result = {'sources': [], 'packages': [], 'missing_references': []}
expected = {'airlines':16, 'airports':1458, 'planes':3322, 'weather':26115, 'flights':336776}
for name, n in expected.items():
    path = ROOT / 'data' / f'nyc_{name}.csv'
    with path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        headers = reader.fieldnames
        count = sum(1 for _ in reader)
    result['sources'].append({'file':path.name, 'rows':count, 'expected':n,
                              'columns':headers, 'pass':count==n,
                              'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})

for filename in ['01_FullLoad.dtsx', '02_IncrementalLoad.dtsx']:
    path = ROOT / 'ssis' / 'NYCFlights_ETL' / 'NYCFlights_ETL' / filename
    tree = ET.parse(path)
    package = {'file':filename, 'data_flows':[], 'sql_tasks':[], 'loops':[],
               'connections':[], 'warning_flags':[]}
    for element in tree.getroot().iter():
        a = attrs(element)
        if local(element.tag)=='Executable':
            name = a.get('ObjectName','')
            if 'forloop' in a.get('ExecutableType','').lower():
                props={attrs(x).get('Name'):x.text for x in element
                       if local(x.tag)=='Property'}
                package['loops'].append({'name':name, **{k:a.get(k,props.get(k))
                    for k in ['InitExpression','EvalExpression','AssignExpression']}})
            obj = next((x for x in element if local(x.tag)=='ObjectData'),None)
            if obj is None:
                continue
            sql = next((x for x in obj if local(x.tag)=='SqlTaskData'),None)
            if sql is not None:
                sa = attrs(sql)
                statement = sa.get('SqlStatementSource','')
                package['sql_tasks'].append({'name':name,'sql':statement,
                    'result_type':sa.get('ResultType'),'bypass_prepare':sa.get('BypassPrepare')})
                if name=='Read Next Month' and re.search(r'SELECT\s+CAST\s*\(\s*12',statement,re.I):
                    package['warning_flags'].append('Read Next Month still forces month 12')
                if re.search(r"THROW\s+\d+\s*,\s*'TEST",statement,re.I):
                    package['warning_flags'].append(f'{name}: temporary THROW test remains')
            pipeline = next((x for x in obj if local(x.tag)=='pipeline'),None)
            if pipeline is not None:
                components=[]
                for c in pipeline.iter():
                    if local(c.tag)!='component':
                        continue
                    ca=attrs(c)
                    # Keep all expressions, not only the last repeated property name.
                    expr_list=[{'property':p.get('name'),'text':p.text}
                               for p in c.iter() if local(p.tag)=='property'
                               and p.get('name') in ['FriendlyExpression','Expression','OpenRowset']]
                    redirects=[attrs(x) for x in c.iter()
                               if local(x.tag) in ['outputColumn','inputColumn']
                               and ('errorRowDisposition' in x.attrib or 'truncationRowDisposition' in x.attrib)]
                    if ca.get('name') == 'Data Conversion':
                        unsafe = [d for d in redirects if
                                  d.get('errorRowDisposition') == 'FailComponent' or
                                  d.get('truncationRowDisposition') == 'FailComponent']
                        if unsafe:
                            package['warning_flags'].append(
                                f'{name}: Data Conversion has {len(unsafe)} outputs using FailComponent; error redirection incomplete')
                    components.append({'name':ca.get('name'),'class':ca.get('componentClassID'),
                                       'expressions':expr_list,'dispositions':redirects})
                outputs={x.get('refId'):x for x in pipeline.iter() if local(x.tag)=='output'}
                paths=[{'from':endpoint(p.get('startId',''),'Outputs'),
                        'to':endpoint(p.get('endId',''),'Inputs'),
                        'error_path':attrs(outputs[p.get('startId')]).get('isErrorOut')=='true'
                            if p.get('startId') in outputs else None}
                       for p in pipeline.iter() if local(p.tag)=='path']
                package['data_flows'].append({'name':name,'components':components,'paths':paths})
        if local(element.tag)=='ConnectionManager' and a.get('ObjectName'):
            entry={'name':a['ObjectName']}
            cs=next((attrs(x).get('ConnectionString') for x in element.iter()
                     if attrs(x).get('ConnectionString')),None)
            if cs:
                for label,key in [('server','Data Source'),('database','Initial Catalog'),('provider','Provider')]:
                    match=re.search(r'(?:^|;)\s*'+re.escape(key)+r'=([^;]*)',cs,re.I)
                    if match:
                        entry[label]=match.group(1)
            package['connections'].append(entry)
    result['packages'].append(package)

for path in ['docs/plan.md','docs/report_outline.md']:
    if not (ROOT/path).exists():
        result['missing_references'].append(path)

inventory = ROOT/'tmp'/'source_inventory.json'
if inventory.exists():
    previous={x['file']:x['sha256'] for x in json.loads(inventory.read_text(encoding='utf-8'))}
    result['sources_unchanged_from_initial_inventory']=all(
        previous.get(x['file'])==x['sha256'] for x in result['sources'])

output=ROOT/'evidence'/'config_audit.json'
output.parent.mkdir(exist_ok=True)
output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print('Sources:',[(x['file'],x['rows'],x['pass']) for x in result['sources']])
print('Sources unchanged:',result.get('sources_unchanged_from_initial_inventory','not checked'))
for p in result['packages']:
    print('\nPACKAGE',p['file'])
    print('Connections:',p['connections'])
    print('Loops:',p['loops'])
    print('SQL tasks:',[(t['name'],t['sql'][:100]) for t in p['sql_tasks']])
    for f in p['data_flows']:
        print('FLOW',f['name'])
        print(' Components:',[c['name'] for c in f['components']])
        print(' Paths:',f['paths'])
        for c in f['components']:
            if 'Split' in c['name']:
                print(' Filter:',c['expressions'])
    print('Warnings:',p['warning_flags'])
print('\nMissing referenced documents:',result['missing_references'])
print('Saved:',output)
