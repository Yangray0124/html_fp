"""One-date scheduled D runner, idempotent, with bounded retries via systemd."""
import argparse,fcntl,hashlib,json,subprocess,sys
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'data/live/E7.2_forecast_2026-11-18';TZ=ZoneInfo('Asia/Taipei')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stamp():return datetime.now(TZ)
def status(state,**kw):
    OUT.mkdir(exist_ok=True,parents=True);record=dict(state=state,updated_at_taipei=stamp().isoformat(),**kw);(OUT/'scheduled_job_status.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n');print(json.dumps(record,ensure_ascii=False),flush=True)
def cleanup():
    # Restore the user's original Linger=no only when this task enabled it.
    config=ROOT/'results/E7.2/forecast_2026-11-18_schedule.json'
    if not config.exists():return
    cfg=json.loads(config.read_text())
    result={}
    for name,command in [('disable_timer',['systemctl','--user','disable','html-fp-d-20261118.timer'])]+([('restore_linger',['loginctl','disable-linger','u4161854'])] if cfg.get('restore_linger_after_job') else []):
        try:
            r=subprocess.run(command,capture_output=True,text=True,timeout=15);result[name]={'returncode':r.returncode,'stderr':r.stderr[-1000:]}
        except Exception as e:result[name]={'error':str(e)}
    (OUT/'scheduler_cleanup.json').write_text(json.dumps(result,indent=2)+'\n')

def check():
    m=json.loads((ROOT/'results/E7.2/forecast_2026-11-18_readiness.json').read_text())
    for p,h in m['source_sha256'].items():assert sha(ROOT/p)==h,p
    assert (ROOT/'.venv/bin/python').exists();return m

def main(mode):
    OUT.mkdir(exist_ok=True,parents=True)
    if mode=='probe':(OUT/'scheduler_probe.json').write_text(json.dumps({'ran_at_taipei':stamp().isoformat(),'purpose':'Test user systemd execution, no forecast'},indent=2)+'\n');return 0
    if mode=='check':
        check();print('Scheduled job source hashes and executable verified; no forecast run.',flush=True);return 0
    with (OUT/'scheduled_job.lock').open('w') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:return 0
        t=stamp();start=datetime(2026,11,18,6,30,tzinfo=TZ);end=datetime(2026,11,18,8,50,tzinfo=TZ)
        if t>=end:
            status('expired_without_new_attempt',reason='No new attempts at or after Nov18 08:50 Taipei; inspect metadata for any earlier completion.');cleanup();return 0
        meta=OUT/'metadata.json'
        if meta.exists():
            m=json.loads(meta.read_text());assert sha(ROOT/m['prediction_path'])==m['prediction_sha256'];status('completed',predicted_up=m['predicted_up'],predicted_down=m['predicted_down'],prediction_path=m['prediction_path']);cleanup();return 0
        if t<start:status('not_yet_due',scheduled_at_taipei=start.isoformat());return 75
        try:check()
        except Exception as e:
            status('retry_pending',reason='Source verification failed: '+str(e));return 1
        status('running')
        with (OUT/'scheduled_job.log').open('a') as log:
            log.write('\nSTART '+t.isoformat()+'\n');log.flush()
            try:r=subprocess.run([str(ROOT/'.venv/bin/python'),str(ROOT/'scripts/forecast_nov18.py'),'--mode','D'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,timeout=240)
            except subprocess.TimeoutExpired:status('retry_pending',reason='Attempt exceeded 240 seconds; systemd retries after 10 minutes.');return 1
        if r.returncode!=0:status('retry_pending',returncode=r.returncode,reason='See scheduled_job.log; systemd retries after 10 minutes.');return r.returncode
        m=json.loads(meta.read_text());assert sha(ROOT/m['prediction_path'])==m['prediction_sha256'];status('completed',predicted_up=m['predicted_up'],predicted_down=m['predicted_down'],prediction_path=m['prediction_path']);cleanup();return 0
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['run','check','probe'],default='run');sys.exit(main(p.parse_args().mode))
