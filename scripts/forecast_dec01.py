"""Build the two E7.7 pre-open submission files for December 1."""
import json

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from e7_7_nov26_review import market_history, OUT as NOV26
from forecast_nov25 import write_once
from replay_nov23_C_D import ROOT, frames, teacher
from e6_0_daily_online import read_inputs, sha
from e7_2_public_futures import predict, PUBLIC
from collect_taifex_tx import parse

TARGET = pd.Timestamp('2026-12-01')
LAST = pd.Timestamp('2026-11-30')
OUT = ROOT/'data/live/E7.7_forecast_2026-12-01'


def check_time():
    now = pd.Timestamp.now(tz='Asia/Taipei')
    assert now.date() == TARGET.date() and 5 <= now.hour < 9, now
    return now.isoformat()


def main():
    check_time()
    archive = OUT/'teacher_1201.zip'
    write_once(archive, (ROOT/'data/1201.zip').read_bytes())
    stock, globals_, ids, _, _ = teacher()
    new, global_new, new_ids = read_inputs(ROOT/'data/fin_pred_data.zip',archive,TARGET)
    assert ids == new_ids
    blank = new[new.date.eq(TARGET)]
    assert blank.stock_id.nunique() == len(blank) == 50
    assert blank[['y','etl:adj_open','etl:adj_close']].eq(-1).all().all()
    stock = pd.concat([stock,new[(new.date>stock.date.max()) & (new.date<TARGET)]],ignore_index=True)
    assert stock.date.max()==LAST
    prior_day = stock[stock.date.eq(LAST)]
    assert prior_day.stock_id.nunique()==50 and prior_day[['etl:adj_open','etl:adj_close']].gt(0).all().all()
    globals_ = pd.concat([globals_,global_new[global_new.date>globals_.date.max()]],ignore_index=True)
    for key,col in [('nasdaq','^IXIC'),('sp500','^GSPC')]:
        quote = json.loads((OUT/f'{key}.json').read_text())['chart']['result'][0]
        dates = pd.to_datetime(quote['timestamp'],unit='s',utc=True).tz_convert('America/New_York')
        levels = pd.Series(quote['indicators']['quote'][0]['close'],index=dates.date)
        np.testing.assert_allclose(globals_.loc[globals_.date.eq(TARGET),col],levels[LAST.date()],rtol=1e-8,atol=.01)
    globals_.loc[globals_.date.eq(TARGET),globals_.columns.difference(['date','^GSPC','^IXIC'])] = np.nan
    old = parse((NOV26/'TX.csv').read_bytes())
    thursday = old[pd.to_datetime(old['交易日期']).eq('2026-11-26') & old['交易時段'].eq('一般')]
    tx = parse((OUT/'TX.csv').read_bytes())
    dates = pd.to_datetime(tx['交易日期'])
    assert set(dates)=={LAST,TARGET} and tx['契約'].eq('TX').all()
    nov30_dir = ROOT/'data/live/E7.7_forecast_2026-11-30'
    frozen_tx = nov30_dir/'TX.csv'
    manifest = json.loads((nov30_dir/'metadata.json').read_text())
    assert sha(frozen_tx) == manifest['input_sha256']['TX.csv']
    previous_tx = parse(frozen_tx.read_bytes())
    previous_dates = pd.to_datetime(previous_tx['交易日期'])
    frozen_sessions = previous_tx[previous_dates.lt(LAST) | previous_tx['交易時段'].eq('盤後')]
    new_sessions = tx[(dates.eq(LAST) & tx['交易時段'].eq('一般')) |
                      (dates.eq(TARGET) & tx['交易時段'].eq('盤後'))]
    public = pd.concat([market_history(), thursday, frozen_sessions, new_sessions], ignore_index=True)
    tr,te,base,mapping = frames(stock,globals_,ids,public,TARGET)
    assert tr.date.max()==LAST and te.stock_id.tolist()==ids and te.last_stock_source_date.eq(LAST).all()
    assert len(base)==63 and te.tx_night_missing.eq(0).all()
    night=mapping[mapping.date.eq(TARGET)].iloc[0]
    assert night.day_source_date==LAST and night.night_source_date==TARGET
    info=dict(date=str(TARGET.date()),train_end=str(LAST.date()),train_rows=len(tr),night_return_pct=100*night.tx_night_return,
              input_sha256={p.name:sha(p) for p in [archive,OUT/'TX.csv',OUT/'nasdaq.json',OUT/'sp500.json']},forecast={})
    details = pd.DataFrame({'id':ids})
    for mode,cols in [('D',base+PUBLIC),('C',base)]:
        score,_,_=predict(tr,te,cols)
        assert np.isfinite(score).all()
        frame=pd.DataFrame({'id':ids,'2026-12-01':(score>0).astype(int)})
        path=OUT/f'prediction_2026-12-01_E7.7_{mode}.csv'
        created=check_time()
        write_once(path,frame.to_csv(index=False).encode())
        pd.testing.assert_frame_equal(pd.read_csv(path,dtype={'id':str}),frame)
        info['forecast'][mode]=dict(generated_taipei=created,up=int((score>0).sum()),sha256=sha(path))
        details[mode+'_pct']=score*100
    write_once(OUT/'details.csv',details.to_csv(index=False).encode())
    path=OUT/'metadata.json'
    if not path.exists():
        write_once(path,(json.dumps(info,indent=2)+'\n').encode())
    print(path.read_text(),flush=True)


if __name__=='__main__':
    with threadpool_limits(limits=4):
        main()
