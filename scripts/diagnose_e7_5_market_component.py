"""Describe common-date variation on already-opened data; no prediction or fit."""
import hashlib,json
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
source=ROOT/'data/live/E7.4/stockday_predictions.csv'
p=pd.read_csv(source,dtype={'stock_id':str},parse_dates=['date'])
p=p[p.strategy.eq('D_rhoN1')].copy()
assert len(p)==2400 and p.date.nunique()==48
assert p.groupby('date').stock_id.nunique().eq(50).all()
assert not p.duplicated(['date','stock_id']).any()
r=p.realized_return.to_numpy();m=p.groupby('date').realized_return.transform('mean').to_numpy();u=r-m
assert np.isfinite(r).all()
np.testing.assert_allclose(np.sum((r-r.mean())**2),np.sum((m-r.mean())**2)+np.sum(u*u),rtol=1e-12)
x=dict(experiment='E7.5',status='design only; descriptive diagnostic completed; no new model trained',
       period_start=str(p.date.min().date()),period_end=str(p.date.max().date()),days=48,stockdays=2400,
       centered_market_variance_share=float(np.sum((m-r.mean())**2)/np.sum((r-r.mean())**2)),
       market_mean_square_share=float(np.sum(m*m)/np.sum(r*r)),
       definition='m_t = equal-weight mean adjusted close/open minus one for fixed 50 course stocks; u_it=r_it-m_t',
       source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
       limitations=['Observed decomposition, not out-of-sample predictive R-squared or forecastable fraction.',
                    'Dates and fixed course universe were previously inspected. No new holdout created.',
                    'Equal-weight 50-stock basket is a course-universe market proxy, not TAIEX.'])
out=ROOT/'results/E7.5';out.mkdir(parents=True,exist_ok=True)
(out/'descriptive_market_component.json').write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(x,ensure_ascii=False,indent=2))
