"""Single evaluator process; stop promptly on an access/billing refusal."""
import fcntl,json,os,pathlib,signal,subprocess,sys,time
code_root=pathlib.Path(__file__).resolve().parent
root=pathlib.Path(os.environ['IAM6_RUN_ROOT']).resolve()
root.mkdir(parents=True,exist_ok=True)
(root/'http-attempts.jsonl').touch(exist_ok=True)
with (root/'evaluator.lock').open('a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 with (root/'http-attempts.jsonl').open() as attempts:
  attempts.seek(0,2)
  proc=subprocess.Popen([sys.executable,str(code_root/'launch.py'),*sys.argv[1:]],start_new_session=True)
  (root/'active-process.json').write_text(json.dumps({'guard_pid':os.getpid(),'evaluator_pid':proc.pid,'argv':sys.argv[1:]})+'\n')
  try:
   while proc.poll() is None:
    position=attempts.tell();line=attempts.readline()
    if not line or not line.endswith('\n'):
     attempts.seek(position);time.sleep(0.2);continue
    entry=json.loads(line)
    if entry.get('status') in (401,402,403):
     (root/'access-stop.json').write_text(json.dumps(entry,indent=2)+'\n')
     os.killpg(proc.pid,signal.SIGTERM)
     print('Stopped on router access/billing refusal:',entry['status'],flush=True)
     proc.wait();sys.exit(3)
   sys.exit(proc.returncode)
  finally:
   if proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM);proc.wait()
