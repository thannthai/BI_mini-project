"""Kiểm thử SQL audit và package SSIS thật trên DB clone; không sửa .dtsx/CSV gốc.

Yêu cầu quyền BACKUP/RESTORE, SSIS runtime và SQLCMD. DB thử mới được giữ lại
để kiểm tra bằng chứng; không tự drop DB hoặc reset database bàn giao.
"""
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone
import argparse
import csv
import hashlib
import json
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser()
parser.add_argument('--server',default=r'lpc:localhost\BI_LAB')
parser.add_argument('--sqlcmd',default=r'C:\Program Files\Microsoft SQL Server\Client SDK\ODBC\180\Tools\Binn\SQLCMD.EXE')
parser.add_argument('--dtexec',default=r'C:\Program Files\Microsoft SQL Server\170\DTS\Binn\DTExec.exe')
args=parser.parse_args()
stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
DB='NYCFlightsBI_TV1_TEST_'+stamp
assert re.fullmatch(r'NYCFlightsBI_TV1_TEST_[0-9TZ]+',DB)
work=ROOT/'tmp'/'fault_tests'/stamp
out=ROOT/'evidence'/'fault_tests'/stamp
work.mkdir(parents=True,exist_ok=False)
out.mkdir(parents=True,exist_ok=False)
sequence=0
results={'test_database':DB,'started_at_utc':stamp,'tests':[]}

def literal(value):
    return "N'"+str(value).replace("'","''")+"'"

def sql(statement,database='master'):
    global sequence
    sequence+=1
    path=work/f'query_{sequence:03d}.sql'
    path.write_text('SET NOCOUNT ON;\nGO\n'+statement,encoding='utf-8')
    command=[args.sqlcmd,'-S',args.server,'-E','-C','-b','-f','65001','-y','0','-w','65535',
             '-d',database,'-i',str(path)]
    run=subprocess.run(command,capture_output=True,timeout=180)
    text=run.stdout.decode('utf-8',errors='replace')+run.stderr.decode('utf-8',errors='replace')
    if run.returncode:
        raise RuntimeError(f'SQL failed ({database}): {text}')
    return text

def sql_json(statement,database='master'):
    text=sql(statement,database)
    start=text.find('{')
    end=text.rfind('}')
    if start<0 or end<start:
        raise RuntimeError('No JSON SQL result: '+text[:500])
    return json.loads(''.join(text[start:end+1].splitlines()))

def fingerprint():
    tables=['airlines','airports','planes','weather','flights','weather_batch','flights_batch']
    counts=' UNION ALL '.join(
        f"SELECT '{t}' AS table_name,COUNT_BIG(*) AS rows,CHECKSUM_AGG(BINARY_CHECKSUM(*)) AS checksum FROM staging.{t}"
        for t in tables)
    return sql_json(f'''SELECT JSON_QUERY((SELECT * FROM ({counts})q FOR JSON PATH)) AS tables,
      JSON_QUERY((SELECT * FROM meta.data_flow WHERE flow_name IN ('inc_weather','inc_flights')
                  ORDER BY flow_name FOR JSON PATH,INCLUDE_NULL_VALUES)) AS checkpoints
      FOR JSON PATH,WITHOUT_ARRAY_WRAPPER;''','NYCFlightsBI')

protected=list((ROOT/'data').glob('*.csv'))+list((ROOT/'ssis').rglob('*.dtsx'))
protected=[p for p in protected if not any(x in ('bin','obj') for x in p.parts)]
hashes={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
main_before=fingerprint()
(out/'production_before.json').write_text(json.dumps(main_before,indent=2),encoding='utf-8')

def record(name,**detail):
    results['tests'].append({'name':name,'result':'PASS',**detail})
    (out/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    print('PASS:',name,flush=True)

try:
    # Clone duy nhất, không dùng WITH REPLACE và không ghi đè database có sẵn.
    exists=sql_json(f'SELECT DB_ID({literal(DB)}) AS db_id FOR JSON PATH,WITHOUT_ARRAY_WRAPPER;')
    assert exists.get('db_id') is None
    backup=work/'production_copy_only.bak'
    sql(f'BACKUP DATABASE [NYCFlightsBI] TO DISK={literal(backup)} WITH COPY_ONLY,COMPRESSION,CHECKSUM;')
    source_files=sql_json('SELECT JSON_QUERY((SELECT name,type FROM NYCFlightsBI.sys.database_files FOR JSON PATH)) AS files FOR JSON PATH,WITHOUT_ARRAY_WRAPPER;')['files']
    moves=[]
    for index,item in enumerate(source_files):
        extension='.ldf' if item['type']==1 else '.mdf'
        moves.append(f'MOVE {literal(item["name"])} TO {literal(work/("test_"+str(index)+extension))}')
    sql(f'RESTORE DATABASE [{DB}] FROM DISK={literal(backup)} WITH '+','.join(moves)+',CHECKSUM;')
    script=(ROOT/'sql'/'12_quality_audit_v2.sql').read_text(encoding='utf-8-sig')
    assert script.count('USE NYCFlightsBI;')==1
    sql(script.replace('USE NYCFlightsBI;',f'USE [{DB}];'))
    for filename in ['25_etl_source_control.sql','04_incremental_procedures.sql','22_sync_reference_data.sql']:
        ddl = (ROOT/'sql'/filename).read_text(encoding='utf-8-sig')
        sql(ddl.replace('USE NYCFlightsBI;', f'USE [{DB}];'),DB)
    record('isolated_clone_created',source='NYCFlightsBI',target=DB)

    def audit(mutation=''):
        statement='BEGIN TRANSACTION;\n'+mutation+"\nEXEC meta.usp_quality_audit @EmitJson=1;\nROLLBACK TRANSACTION;"
        return sql_json(statement,DB)

    baseline=audit()
    (out/'audit_baseline.json').write_text(json.dumps(baseline,ensure_ascii=False,indent=2),encoding='utf-8')
    assert baseline['audit_version']=='2.0'
    def observed(a,name):
        return next(x['observed'] for x in a['checks'] if x['check_name']==name)
    assert observed(baseline,'wind_speed_above_200')==1
    record('audit_baseline_contract',checks=len(baseline['checks']))

    a=audit('ALTER TABLE staging.planes ALTER COLUMN tailnum VARCHAR(10) NULL; UPDATE TOP(1) staging.planes SET tailnum=NULL;')
    assert observed(a,'null_key_planes')==1
    record('R1_detects_null_natural_key',observed=1)

    a=audit('\n'.join(f'INSERT INTO staging.{t} SELECT TOP(1) * FROM staging.{t};' for t in ('airlines','airports','planes','weather','flights')))
    duplicate_checks=[x for x in a['checks'] if x['rule_code']=='R2']
    assert len(duplicate_checks)==5 and all(x['observed']==1 for x in duplicate_checks)
    record('R2_detects_duplicate_keys_all_five_tables',observed_groups={x['check_name']:x['observed'] for x in duplicate_checks})

    a=audit('UPDATE TOP(1) staging.weather SET month=13,day=32,hour=24,humid=101,wind_dir=361; UPDATE TOP(1) staging.flights SET day=32,sched_arr_time=2360,minute=59;')
    r3=[x for x in a['checks'] if x['rule_code']=='R3']
    assert len(r3)==6 and all(x['observed']>=1 for x in r3)
    record('R3_detects_invalid_calendar_hhmm_humidity_direction',checks={x['check_name']:x['observed'] for x in r3})

    a=audit('UPDATE staging.weather SET wind_speed=200 WHERE wind_speed>200;')
    assert observed(a,'wind_speed_above_200')==0
    b=audit('UPDATE staging.weather SET wind_speed=250 WHERE wind_speed>200;')
    assert observed(b,'wind_speed_above_200')==1
    record('R4_boundary_200_allowed_250_flagged',at_200=0,at_250=1)

    a=audit("UPDATE TOP(1) staging.flights SET tailnum='TEST_DQ',dest='ZZZ',origin='ZZZ' WHERE tailnum IS NOT NULL AND EXISTS(SELECT 1 FROM staging.planes p WHERE p.tailnum=staging.flights.tailnum) AND EXISTS(SELECT 1 FROM staging.airports p WHERE p.faa=staging.flights.dest) AND EXISTS(SELECT 1 FROM staging.weather w WHERE w.origin=staging.flights.origin AND w.time_hour=staging.flights.time_hour);")
    for name in ('unmatched_nonnull_tailnum','unmatched_destination','missing_weather_reference','unmatched_origin'):
        assert observed(a,name)==observed(baseline,name)+1,name
    record('R5_detects_added_missing_references',added_per_check=1)

    # Bản CSV thử riêng: cùng số dòng nguồn, chỉ một ô temp bị làm sai.
    with (ROOT/'data/nyc_weather.csv').open(encoding='utf-8-sig',newline='') as handle:
        reader=csv.DictReader(handle)
        fields=reader.fieldnames
        weather=list(reader)
    assert weather[0]['year']=='2013' and weather[0]['month']=='1'
    fixture={}
    for name,value in [('bad_numeric','BAD_TEMP_TV1'),('source_truncation','X'*256)]:
        path=work/f'weather_{name}.csv'
        with path.open('w',encoding='utf-8',newline='') as handle:
            writer=csv.DictWriter(handle,fieldnames=fields,lineterminator='\n')
            writer.writeheader()
            for index,row in enumerate(weather):
                writer.writerow({**row,'temp':value} if index==0 else row)
        fixture[name]=path

    package=ROOT/'ssis/NYCFlights_ETL/NYCFlights_ETL/02_IncrementalLoad.dtsx'
    ns={'d':'www.microsoft.com/SqlServer/Dts'}
    tree=ET.parse(package)
    managers=tree.findall('./d:ConnectionManagers/d:ConnectionManager',ns)
    sql_managers=[c.attrib['{'+ns['d']+'}ObjectName'] for c in managers
                  if c.attrib.get('{'+ns['d']+'}CreationName')=='OLEDB']
    assert len(sql_managers)==2,sql_managers
    connection=f'Data Source={args.server};Initial Catalog={DB};Provider=MSOLEDBSQL.1;Integrated Security=SSPI;Auto Translate=False;'

    test_data = work/'data'
    test_data.mkdir()
    for filename in ('airlines','airports','planes','flights'):
        shutil.copyfile(ROOT/'data'/f'nyc_{filename}.csv',test_data/f'nyc_{filename}.csv')

    def execute(name,weather_path,validate=False):
        shutil.copyfile(weather_path,test_data/'nyc_weather.csv')
        command=[args.dtexec,'/FILE',str(package),'/REPORTING','EW',
                 '/SET',rf'\Package.Variables[User::ProjectRoot].Properties[Value];{ROOT}',
                 '/SET',rf'\Package.Variables[User::ReferenceDataRoot].Properties[Value];{test_data}']
        for manager in sql_managers:
            command+=['/CONNECTION',manager+';'+connection]
        if validate:
            command+=['/VALIDATE']
        run=subprocess.run(command,capture_output=True,timeout=240)
        text=run.stdout.decode(errors='replace')+run.stderr.decode(errors='replace')
        # Chỉ chuẩn hóa CRLF/khoảng trắng cuối dòng, giữ nguyên thông báo DTExec.
        text='\n'.join(line.rstrip() for line in text.replace('\r','').split('\n')).rstrip()+'\n'
        (out/(name+'.log')).write_text(text,encoding='utf-8',newline='\n')
        (out/(name+'_command.json')).write_text(json.dumps(command,indent=2),encoding='utf-8')
        return run.returncode,text

    code,text=execute('runtime_overrides_validation',ROOT/'data/nyc_weather.csv',validate=True)
    assert code==0,text
    record('DTExec_runtime_override_validation',exit_code=code,sql_connections=sql_managers)

    assert DB.startswith('NYCFlightsBI_TV1_TEST_')
    sql("TRUNCATE TABLE staging.weather; TRUNCATE TABLE staging.flights; TRUNCATE TABLE staging.weather_batch; TRUNCATE TABLE staging.flights_batch; UPDATE meta.data_flow SET lset='20130101',cet='20130101',last_status_key=2,last_rows_inserted=0 WHERE flow_name IN ('inc_weather','inc_flights');",DB)

    def state():
        return sql_json('''SELECT
          (SELECT COUNT_BIG(*) FROM staging.weather) AS weather_rows,
          (SELECT COUNT_BIG(*) FROM staging.flights) AS flight_rows,
          JSON_QUERY((SELECT flow_name,lset,cet,last_status_key FROM meta.data_flow
            WHERE flow_name IN ('inc_weather','inc_flights') ORDER BY flow_name FOR JSON PATH)) AS checkpoints,
          (SELECT MAX(event_log_key) FROM meta.event_log) AS last_event,
          (SELECT COUNT_BIG(*) FROM meta.ingest_error) AS row_errors
          FOR JSON PATH,WITHOUT_ARRAY_WRAPPER;''',DB)

    before=state()
    test_start_event=before['last_event']
    code,text=execute('weather_bad_numeric',fixture['bad_numeric'])
    after=state()
    assert code==1,text
    assert after['weather_rows']==0 and after['flight_rows']==0,after
    assert all(c['lset']=='2013-01-01' and c['last_status_key']==3 for c in after['checkpoints']),after
    assert after['row_errors']==before['row_errors']+1,after
    record('bad_numeric_redirected_commit_refused_checkpoint_unchanged',exit_code=code,before=before,after=after)

    before=state()
    code,text=execute('weather_source_truncation',fixture['source_truncation'])
    after=state()
    assert code==1,text
    assert after['weather_rows']==0 and after['flight_rows']==0,after
    assert all(c['lset']=='2013-01-01' and c['last_status_key']==3 for c in after['checkpoints']),after
    errors=sql_json(f'''SELECT JSON_QUERY((SELECT run_id,message FROM meta.event_log
      WHERE event_log_key>{before['last_event']} AND event_type_key=3 FOR JSON PATH)) AS errors
      FOR JSON PATH,WITHOUT_ARRAY_WRAPPER;''',DB)['errors']
    assert len(errors)==1 and errors[0]['message'].startswith('Task:'),errors
    record('source_failure_logged_by_OnError_before_commit',exit_code=code,before=before,after=after,errors=errors)

    code,text=execute('retry_clean_all_12_months',ROOT/'data/nyc_weather.csv')
    after=state()
    assert code==0,text
    assert after['weather_rows']==26115 and after['flight_rows']==336776,after
    assert all(c['lset']=='2014-01-01' and c['last_status_key']==2 for c in after['checkpoints']),after
    record('retry_clean_source_loads_all_12_months',exit_code=code,after=after,
           warning_codes=dict(Counter(re.findall(r'Code:\s+(0x[0-9A-Fa-f]+)',text))))

    code,text=execute('retry_completed_noop',ROOT/'data/nyc_weather.csv')
    noop=state()
    assert code==0 and noop['weather_rows']==26115 and noop['flight_rows']==336776,text
    differences=sql_json('''SELECT
      (SELECT COUNT_BIG(*) FROM (SELECT * FROM staging.weather EXCEPT SELECT * FROM demo_backup.weather_full)q) AS weather_target_minus_snapshot,
      (SELECT COUNT_BIG(*) FROM (SELECT * FROM demo_backup.weather_full EXCEPT SELECT * FROM staging.weather)q) AS weather_snapshot_minus_target,
      (SELECT COUNT_BIG(*) FROM (SELECT * FROM staging.flights EXCEPT SELECT * FROM demo_backup.flights_full)q) AS flights_target_minus_snapshot,
      (SELECT COUNT_BIG(*) FROM (SELECT * FROM demo_backup.flights_full EXCEPT SELECT * FROM staging.flights)q) AS flights_snapshot_minus_target,
      (SELECT COUNT_BIG(*) FROM (SELECT origin,time_hour FROM staging.weather GROUP BY origin,time_hour HAVING COUNT_BIG(*)>1)q) AS weather_duplicate_groups,
      (SELECT COUNT_BIG(*) FROM (SELECT year,month,day,carrier,flight,origin,sched_dep_time FROM staging.flights GROUP BY year,month,day,carrier,flight,origin,sched_dep_time HAVING COUNT_BIG(*)>1)q) AS flights_duplicate_groups
      FOR JSON PATH,WITHOUT_ARRAY_WRAPPER;''',DB)
    assert all(v==0 for v in differences.values()),differences
    record('repeat_noop_and_exact_snapshot_no_duplicates',exit_code=code,differences=differences)
    proof=sql_json(f'''SELECT
      JSON_QUERY((SELECT TOP(1) run_id,source_file,error_code,error_column,raw_payload,error_at_utc
        FROM meta.ingest_error ORDER BY ingest_error_key DESC FOR JSON PATH)) AS row_error,
      JSON_QUERY((SELECT event_log_key,run_id,event_type_key,status_key,batch_start,batch_end_exclusive,
        rows_read,rows_inserted,message FROM meta.event_log WHERE event_log_key>{test_start_event}
        ORDER BY event_log_key FOR JSON PATH)) AS test_events
      FOR JSON PATH,WITHOUT_ARRAY_WRAPPER;''',DB)
    (out/'sql_error_and_recovery_proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2),encoding='utf-8')
    results['result']='PASS'
except Exception as error:
    results['result']='FAILED'
    results['failure']=str(error)
    raise
finally:
    main_after=fingerprint()
    (out/'production_after.json').write_text(json.dumps(main_after,indent=2),encoding='utf-8')
    results['production_data_and_incremental_checkpoints_unchanged']=main_before==main_after
    results['source_and_package_hashes_unchanged']=all(hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==digest for rel,digest in hashes.items())
    (out/'protected_file_hashes.json').write_text(json.dumps(hashes,indent=2),encoding='utf-8')
    (out/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
    if not results['production_data_and_incremental_checkpoints_unchanged'] or not results['source_and_package_hashes_unchanged']:
        raise RuntimeError('Protected production state changed; inspect evidence before continuing.')
results['finished_at_utc']=datetime.now(timezone.utc).isoformat()
(out/'results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
(ROOT/'evidence/latest_fault_test.json').write_text(json.dumps({
    'result':'PASS','test_count':len(results['tests']),
    'evidence_directory':'fault_tests/'+stamp,'test_database':DB,
    'production_data_and_incremental_checkpoints_unchanged':True,
    'source_and_package_hashes_unchanged':True},indent=2),encoding='utf-8')
print('DONE:',out,flush=True)
