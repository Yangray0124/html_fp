"""Fixed Nov26 D retrospective score and Nov27 C using the Nov26 archive."""
import json
import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits
from forecast_nov25 import OUT as NOV25, write_once
from replay_nov23_C_D import ROOT, P as NOV23, frames, teacher, prior_public
from e6_0_daily_online import read_inputs, sha
from e7_2_public_futures import predict, PUBLIC
from collect_taifex_tx import parse

DAY = pd.Timestamp('2026-11-26')
NEXT = DAY + pd.Timedelta(days=1)
OUT = ROOT / 'data/live/E7.7_replay_2026-11-26'
C_OUT = ROOT / 'data/live/E7.7_forecast_2026-11-27_evening'


def market_history():
    history, _ = prior_public()
    parts = [history]
    meta = json.loads((ROOT/'data/live/E7.2_forecast_2026-11-18/metadata.json').read_text())
    for name, digest in meta['source_sha256'].items():
        if '/E7.2_forecast_2026-11-18/TX_' in name:
            assert sha(ROOT/name) == digest
            x = parse((ROOT/name).read_bytes())
            parts.append(x[x['交易時段'].eq('一般' if 'TX_20261117_' in name else '盤後')])
    x = parse((NOV23/'TX_20261118_20261123.csv').read_bytes())
    parts.append(x[pd.to_datetime(x['交易日期']).gt('2026-11-18') | x['交易時段'].eq('一般')])
    parts.append(parse((NOV25/'TX.csv').read_bytes()))
    x = parse((OUT/'TX.csv').read_bytes())
    date = pd.to_datetime(x['交易日期'])
    parts.append(x[(date.eq(DAY) & x['交易時段'].eq('盤後')) |
                   (date.eq(DAY-pd.Timedelta(days=1)) & x['交易時段'].eq('一般'))])
    return pd.concat(parts, ignore_index=True)


def run():
    stock, global_history, ids, _, _ = teacher()
    archive = OUT / 'teacher_1126.zip'
    write_once(archive, (ROOT/'data/1126.zip').read_bytes())
    recent, global_recent, recent_ids = read_inputs(ROOT/'data/fin_pred_data.zip', archive, DAY)
    assert ids == recent_ids
    stock = pd.concat([stock, recent[recent.date > stock.date.max()]], ignore_index=True)
    globals_ = pd.concat([global_history,global_recent[global_recent.date > global_history.date.max()]], ignore_index=True)
    for key, field in [('nasdaq','^IXIC'),('sp500','^GSPC')]:
        quotes = json.loads((OUT/f'{key}.json').read_text())['chart']['result'][0]
        dates = pd.to_datetime(quotes['timestamp'],unit='s',utc=True).tz_convert('America/New_York')
        close = pd.Series(quotes['indicators']['quote'][0]['close'],index=dates.date)
        np.testing.assert_allclose(globals_.loc[globals_.date.eq(DAY),field],close.loc[(DAY-pd.Timedelta(days=1)).date()],rtol=1e-8,atol=.01)
    public = market_history()
    C_OUT.mkdir(exist_ok=True)
    results = {}
    for target,mode,folder in [(DAY,'D',OUT),(NEXT,'C',C_OUT)]:
        history = stock[stock.date < target]
        last = target-pd.Timedelta(days=1)
        assert history.date.max()==last and history[history.date.eq(last)].stock_id.nunique()==50
        usable = globals_.copy()
        usable.loc[usable.date.eq(target),usable.columns.difference(['date','^IXIC','^GSPC'])] = np.nan
        tr,te,cols,mapping = frames(history,usable,ids,public,target)
        if mode=='D':
            assert te.tx_night_missing.eq(0).all() and mapping.loc[mapping.date.eq(target),'day_source_date'].iloc[0]==last
            cols = cols + PUBLIC
        scores,_,_ = predict(tr,te,cols)
        assert np.isfinite(scores).all() and te.stock_id.tolist()==ids and tr.date.max()==last
        labels = (scores>0).astype(int)
        prefix = 'replay' if mode=='D' else 'prediction'
        name = f'{prefix}_{target.date()}_E7.7_{mode}.csv'
        csv = pd.DataFrame({'id':ids,str(target.date()):labels})
        now = pd.Timestamp.now(tz='Asia/Taipei')
        if mode=='C':assert now < NEXT.tz_localize('Asia/Taipei')+pd.Timedelta(hours=9)
        write_once(folder/name,csv.to_csv(index=False).encode())
        report=dict(target=str(target.date()),mode=mode,generated_taipei=now.isoformat(),train_end=str(last.date()),train_rows=len(tr),up=int(labels.sum()),sha256=sha(folder/name))
        if mode=='D':
            actual = stock[stock.date.eq(target)].set_index('stock_id').loc[ids]
            assert actual[['etl:adj_open','etl:adj_close']].gt(0).all().all()
            ret = 100*(actual['etl:adj_close']/actual['etl:adj_open']-1)
            truth = ret.gt(0).astype(int)
            assert np.array_equal(truth,actual.y)
            details = pd.DataFrame(dict(id=ids,pred=labels,estimated_pct=100*scores,actual=truth.to_numpy(),return_pct=ret.to_numpy()))
            details.to_csv(folder/'scored_50stocks.csv',index=False)
            ar = np.mean((2*labels-1)*ret)
            np.testing.assert_allclose(ar,np.mean(np.where(labels==truth,ret.abs(),-ret.abs())))
            report.update(status='After-close replay using the Nov26 archive; no pre-open snapshot for this target.',
                          correct=int((labels==truth).sum()),AR_pct=ar,always_down_AR_pct=-ret.mean(),
                          actual_up=int(truth.sum()),actual_down=int((ret<0).sum()),flat=int((ret==0).sum()),correct_up=int(((labels==1)&(truth==1)).sum()))
        else:
            report.update(status='Evening C, latest available US2 teacher row Nov26; US market closed Nov26; target night incomplete.')
        results[mode]=report
    results['source_hashes']={p.name:sha(p) for p in [archive,OUT/'TX.csv',OUT/'nasdaq.json',OUT/'sp500.json']}
    path=ROOT/'results/E7.7/nov26_replay_nov27_evening.json'
    path.write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps(results,indent=2))

if __name__=='__main__':
    with threadpool_limits(limits=4):
        run()
