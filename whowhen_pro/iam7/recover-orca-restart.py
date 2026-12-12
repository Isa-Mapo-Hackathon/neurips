"""One-off offline recovery of settled archives; never releases uncertain liabilities."""
import datetime
import fcntl
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path.cwd()/'whowhen_pro/iam7/execution'))
from budget import Ledger, durable_write
from continue_run import load_records, progress
from launch import EVIDENCE, MODEL_DIR, FIRST_ID, validate_store
from retention import expected_record
from whowhen_eval.run import iter_trace_refs
from whowhen_eval.prompts import load_taxonomy

root=Path('whowhen-pro/iam7-glm5')
assert (root/'PAID_INFERENCE_SUSPENDED').exists()
with (root/'evaluator.lock').open('a') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    ledger=Ledger(root);before=ledger.snapshot()
    ids=(EVIDENCE/'ordered_ids.txt').read_text().splitlines()
    records=load_records(root,set(ids))
    original={p:p.read_bytes() for p in (root/'results'/MODEL_DIR).glob('*.jsonl')}
    http_before=(root/'http-attempts.jsonl').read_bytes()
    refs={ref.trace_id:ref for ref in iter_trace_refs(root/'frozen',modality='text')}
    taxonomy=load_taxonomy(root/'frozen')
    validate_store(root,[])
    settled={e['trace_id'] for e in before['entries'] if e['state']=='settled'}
    assert set(records)<=settled
    pending=[]
    pinned={x['trace_id']:x for x in ledger.record_digests()}
    for entry in before['entries']:
        tid=entry['trace_id']
        if entry['state']!='settled':
            assert tid not in records
            continue
        if tid==FIRST_ID:
            ledger.pin_record(tid,records[tid],None)
            continue
        expected,digest=expected_record(root,entry,refs[tid],taxonomy)
        if tid in records:
            assert all(records[tid].get(k)==v for k,v in expected.items())
            ledger.pin_record(tid,records[tid],digest)
        else:
            assert tid not in pinned,'Pinned original metadata needs separate recovery; do not invent it'
            audit=json.loads(entry['audit'])
            record=dict(expected,timestamp=audit['time'],duration_s=None,
                        recovered_from_http_archive=True,duration_unavailable_due_to_interruption=True)
            pending.append((tid,record,digest))
    for tid,record,digest in pending:
        path=root/'results'/MODEL_DIR/(record['benchmark']+'.jsonl')
        old=path.read_bytes() if path.exists() else b''
        durable_write(path,old+(json.dumps(record,ensure_ascii=False)+'\n').encode())
        ledger.pin_record(tid,record,digest)
        records[tid]=record
    after=ledger.snapshot()
    assert before==after,'Recovery changed charge accounting'
    assert (root/'http-attempts.jsonl').read_bytes()==http_before
    assert all(path.read_bytes().startswith(data) for path,data in original.items())
    assert set(records)==settled
    uncertain=[e['trace_id'] for e in after['entries'] if e['state']!='settled']
    report={'time':datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'mode':'offline_settled_archive_recovery_with_uncertain_siblings_preserved',
            'provider_requests':0,'recovered_ids':[t for t,_,_ in pending],
            'saved_count':len(records),'exact_step_numerator':sum(r['score']['step'] for r in records.values()),
            'unresolved_ids':uncertain,'unattempted_count':len(ids)-after['attempts'],
            'actual_nusd':after['actual_nusd'],'reserved_nusd':after['reserved_nusd'],
            'accounting_unchanged':True,'existing_result_bytes_preserved':True,
            'http_log_sha256':hashlib.sha256(http_before).hexdigest(),
            'duration_note':'Recovered duration is null; timestamp is archived request-audit time'}
    durable_write(root/'orca-restart-recovery.json',(json.dumps(report,indent=2)+'\n').encode())
    progress(root,ledger,records,ids,'blocked_uncertain_after_orca_restart',
             'Three admitted calls have no archived response; keep liabilities and prohibit replay')
    print(json.dumps(report))
