"""Frozen teacher snapshots and public TX inputs shared by retrospective experiments."""
import json,sys
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experiments'),str(ROOT/'scripts')]
from e6_0_daily_online import read_inputs,sha
from e7_2_public_futures import SOURCE
from collect_taifex_tx import parse

def stocks(end):
    end=pd.Timestamp(end)
    raw,g,ids=read_inputs(ROOT/'data/fin_pred_data.zip',ROOT/'data/1112.zip',min(end,pd.Timestamp('2026-11-12')))
    if end>=pd.Timestamp('2026-11-13'):
        new,ng,nids=read_inputs(ROOT/'data/fin_pred_data.zip',ROOT/'data/1113.zip',min(end,pd.Timestamp('2026-11-13')));assert nids==ids
        a=raw.set_index(['date','stock_id']).sort_index();b=new.set_index(['date','stock_id']).sort_index();common=a.index.intersection(b.index)
        assert len(common)==len(a);pd.testing.assert_frame_equal(a.loc[common],b.loc[common])
        a=g.set_index('date').sort_index();b=ng.set_index('date').sort_index();common=a.index.intersection(b.index)
        assert len(common)==len(a);pd.testing.assert_frame_equal(a.loc[common],b.loc[common])
        raw=pd.concat([raw,new[new.date>raw.date.max()]],ignore_index=True).sort_values(['date','stock_id']).reset_index(drop=True)
        g=pd.concat([g,ng[ng.date>g.date.max()]],ignore_index=True).sort_values('date').reset_index(drop=True)
    return raw,g,ids

def public(end):
    end=pd.Timestamp(end);x=pd.read_csv(SOURCE,dtype=str)
    if end>=pd.Timestamp('2026-11-13'):
        path=ROOT/'data/live/E7.2/2026-11-13/TX_20261113.csv'
        assert sha(path)==json.loads((path.parent/'download_metadata.json').read_text())['sha256']
        x=pd.concat([x,parse(path.read_bytes())],ignore_index=True)
    if end>=pd.Timestamp('2026-11-16'):
        path=ROOT/'data/live/E7.2_forecast_2026-11-16/TX_20261116.csv'
        assert sha(path)==json.loads((path.parent/'download_metadata.json').read_text())['sha256']
        extra=parse(path.read_bytes());extra=extra[extra['交易時段'].eq('盤後')]
        x=pd.concat([x,extra],ignore_index=True)
    dates=pd.to_datetime(x['交易日期'])
    return x[(dates<end)|(dates.eq(end)&x['交易時段'].eq('盤後'))].copy()

def placeholder(raw,ids,target,value=1.):
    target=pd.Timestamp(target);assert raw.date.max()<target
    blank=pd.DataFrame(np.nan,index=range(len(ids)),columns=[c for c in raw if c not in ['date','stock_id']]);blank['date']=target;blank['stock_id']=ids
    for c in ['etl:adj_open','etl:adj_close','etl:adj_high','etl:adj_low']:blank[c]=value
    blank['y']=0
    if value!=1.:
        for c in blank:
            if c not in ['date','stock_id']:blank[c]=123.
        blank['etl:adj_open']=100.;blank['etl:adj_close']=103.;blank['etl:adj_high']=103.;blank['etl:adj_low']=100.;blank['y']=1
    return pd.concat([raw,blank],ignore_index=True)

def public_actual():
    path=ROOT/'data/live/E7.2_score_2026-11-16_public/public_scored_50stocks.csv'
    x=pd.read_csv(path,dtype={'id':str});assert len(x)==x.id.nunique()==50
    assert np.isfinite(x[['open','close']]).all().all() and x[['open','close']].gt(0).all().all()
    np.testing.assert_allclose(x.return_pct,100*(x.close/x.open-1),atol=1e-10)
    x=x.rename(columns={'id':'stock_id','actual':'y'});x['date']=pd.Timestamp('2026-11-16');x['realized_return']=x.close/x.open-1
    return x[['date','stock_id','name','y','realized_return']]

def source_paths(end):
    end=pd.Timestamp(end)
    p=[ROOT/'data/fin_pred_data.zip',ROOT/'data/1112.zip',SOURCE,Path(__file__),ROOT/'experiments/e6_0_daily_online.py',ROOT/'experiments/e7_1_grouped_ridge.py',ROOT/'experiments/e7_2_public_futures.py']
    if end>=pd.Timestamp('2026-11-13'):p += [ROOT/'data/1113.zip',ROOT/'data/live/E7.2/2026-11-13/TX_20261113.csv']
    if end>=pd.Timestamp('2026-11-16'):p += [ROOT/'data/live/E7.2_forecast_2026-11-16/TX_20261116.csv']
    return p
