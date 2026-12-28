"""Free official TAIFEX monthly TX downloads with immutable raw-body manifests."""
import argparse,csv,hashlib,io,json,time,urllib.parse,urllib.request
from datetime import datetime,timezone
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
URL='https://www.taifex.com.tw/cht/3/futDataDown'

def decode(body):
    try:return body.decode('utf-8-sig')
    except UnicodeDecodeError:return body.decode('cp950')

def parse(body):
    rows=list(csv.reader(io.StringIO(decode(body))));assert rows and rows[0][0]=='交易日期','Not a market CSV'
    width=len(rows[0]);assert all(not any(r[width:]) for r in rows[1:]),'Unexpected extra CSV fields'
    d=pd.DataFrame([r[:width] for r in rows[1:] if r and len(r)>=width],columns=rows[0])
    for c in d:d[c]=d[c].str.strip()
    return d

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--end',default='2026-11-12');args=ap.parse_args()
    end=pd.Timestamp(args.end);out=ROOT/'data/live/E7.2/taifex';out.mkdir(parents=True,exist_ok=True)
    manifest=[];frames=[]
    months=pd.date_range('2019-12-01',end,freq='MS')
    for i,start in enumerate(months):
        stop=min(start+pd.offsets.MonthEnd(),end);params=dict(down_type='1',commodity_id='TX',commodity_id2='',queryStartDate=start.strftime('%Y/%m/%d'),queryEndDate=stop.strftime('%Y/%m/%d'))
        path=out/f'TX_{start:%Y%m%d}_{stop:%Y%m%d}.csv';mp=path.with_suffix('.json')
        if path.exists():
            body=path.read_bytes();record=json.loads(mp.read_text());assert hashlib.sha256(body).hexdigest()==record['sha256']
        else:
            req=urllib.request.Request(URL,data=urllib.parse.urlencode(params).encode(),headers={'User-Agent':'Mozilla/5.0 (academic research)','Referer':'https://www.taifex.com.tw/cht/3/futDailyMarketView'})
            for attempt in range(3):
                try:
                    with urllib.request.urlopen(req,timeout=30) as response:body=response.read();status=response.status
                    frame=parse(body);assert len(frame)>0
                    break
                except Exception:
                    if attempt==2:raise
                    time.sleep(2)
            record=dict(url=URL,method='POST',params=params,http_status=status,downloaded_at_utc=datetime.now(timezone.utc).isoformat(),sha256=hashlib.sha256(body).hexdigest(),bytes=len(body),file=path.name)
            path.write_bytes(body);mp.write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n');time.sleep(.25)
        d=parse(body);dates=pd.to_datetime(d['交易日期']);assert dates.between(start,stop).all();assert d['契約'].eq('TX').all()
        frames.append(d);manifest.append(record)
        (out/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
        print(f'{i+1}/{len(months)} {start:%Y-%m} rows={len(d)}',flush=True)
    allrows=pd.concat(frames,ignore_index=True);assert not allrows.duplicated(['交易日期','契約','到期月份(週別)','交易時段']).any()
    allrows.to_csv(out/'TX_all.csv',index=False)
    print('COMPLETE',len(allrows),flush=True)

if __name__=='__main__':main()
