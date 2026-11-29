"""C1 PostgreSQL HTTP benchmark; uses the same four operations as previous HTTP baseline."""
import csv,json,time,uuid
from datetime import datetime,timezone
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError,URLError
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'results'/'postgresql_http'
BASE='http://127.0.0.1:8002'
ALICE='0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266'
BOB='0x70997970C51812dc3A010C7d01b50e0d17dc79C8'
REPEATS=5

def call(method,path,payload=None):
    req=Request(BASE+path,method=method,data=json.dumps(payload).encode() if payload is not None else None,
                headers={'Content-Type':'application/json'})
    start=time.perf_counter()
    try:
        with urlopen(req,timeout=45) as response: status=response.status;body=json.loads(response.read())
    except HTTPError as exc:status=exc.code;body=json.loads(exc.read())
    except URLError as exc:status=0;body={'error':str(exc)}
    return status,body,round((time.perf_counter()-start)*1000,4)

def main():
    DEST.mkdir(parents=True,exist_ok=True)
    rows=[]
    for run in range(1,REPEATS+1):
        sid='PG_HTTP_'+uuid.uuid4().hex[:16]
        operations=[('issue','POST','/securities',{'security_id':sid,'nominal_value':1000,'owner':ALICE},201,ALICE),
                    ('read_after_issue','GET',f'/securities/{sid}',None,200,ALICE),
                    ('transfer','POST',f'/securities/{sid}/transfer',{'sender':ALICE,'new_owner':BOB},200,BOB),
                    ('read_after_transfer','GET',f'/securities/{sid}',None,200,BOB)]
        for op,method,path,payload,expected,owner in operations:
            status,body,latency=call(method,path,payload)
            success=status==expected and body.get('owner','').lower()==owner.lower()
            rows.append({'run':run,'system':'postgresql','security_id':sid,'operation':op,'latency_ms':latency,
                         'http_status':status,'success':success,'error':'' if success else json.dumps(body)[:500]})
            print(f'postgresql run={run} {op:20} {latency:9.3f} ms status={status} success={success}')
            if not success:break
    path=DEST/f'postgresql_http_{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}_{uuid.uuid4().hex[:6]}.csv'
    with path.open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=['run','system','security_id','operation','latency_ms','http_status','success','error'])
        writer.writeheader();writer.writerows(rows)
    print(f'\nSaved {len(rows)} measurements to {path}')
    if not all(row['success'] for row in rows):raise SystemExit('HTTP benchmark failed; inspect CSV')
if __name__=='__main__':main()
