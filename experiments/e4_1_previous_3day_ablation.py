"""E4.1 exploratory ablation: does separately exposing the last 3 intraday days improve E4.0?

Run: python experiments/e4_1_previous_3day_ablation.py --zip fin_pred_data.zip
Uses ONLY teacher ZIP, data through May 2026, same seven historical walk-forward
folds. No 2026 Jun–Aug already-opened test for tuning. Trains original 14
and new 19 predictor Huber-LightGBM on identical folds, same hyperparams.
"""
from __future__ import annotations
import argparse,io,json,zipfile
from pathlib import Path
import numpy as np,pandas as pd
from threadpoolctl import threadpool_limits
from e4_0_return_regression import load_data,make_model,FOLDS,EXT

NEW=['prev_intraday_lag2','prev_intraday_lag3',
     'prev3_intraday_up_count','prev3_cc_momentum',
     'prev3_intraday_sum']

def add_features(data, zip_path):
    features=[]
    with zipfile.ZipFile(zip_path) as z:
        ids=list(map(str,json.loads(z.read('data/info.json'))['Top50@Y']))
        for stock_id in ids:
            s=pd.read_csv(io.BytesIO(z.read(f'data/market/{stock_id}.csv')),
                parse_dates=['date']).sort_values('date')
            r=s['etl:adj_close']/s['etl:adj_open']-1
            c=s['etl:adj_close']
            frame=pd.DataFrame({
                'date':s.date,'stock_id':stock_id,
                'prev_intraday_lag2':r.shift(2),
                'prev_intraday_lag3':r.shift(3),
                'prev3_intraday_up_count':
                    ((r.shift(1)>0).astype(float)
                    +(r.shift(2)>0).astype(float)
                    +(r.shift(3)>0).astype(float)),
                'prev3_cc_momentum':c.shift(1)/c.shift(4)-1,
                'prev3_intraday_sum':r.shift(1)+r.shift(2)+r.shift(3)
            })
            features.append(frame)
    new=pd.concat(features,ignore_index=True)
    assert new.date.max()<=pd.Timestamp('2026-08-31')
    d=data.merge(new,on=['date','stock_id'],how='left',validate='one_to_one')
    assert len(d)==len(data) and d.date.max()<pd.Timestamp('2026-06-01')
    return d

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--zip',default='fin_pred_data.zip',type=Path)
    p.add_argument('--outdir',default='results/E4.1',type=Path)
    a=p.parse_args();a.outdir.mkdir(parents=True,exist_ok=True)
    d=add_features(load_data(a.zip),a.zip)
    rows=[]
    for name,cols in [('original_E4_14',EXT),
                      ('E4_plus_previous_3days_19',EXT+NEW)]:
        for fold,beg,end in FOLDS:
            tr=d[d.date<beg]
            va=d[(d.date>=beg)&(d.date<end)]
            assert tr.date.max()<va.date.min()
            model=make_model('huber_lgbm',len(cols))
            with threadpool_limits(limits=2):
                model.fit(tr[cols],tr.realized_return.to_numpy()*100)
                pr=model.predict(va[cols])/100.
            up=(pr>0).astype(int)
            actual=va.realized_return.to_numpy()
            signed=(2*up-1)*actual
            rows.append(dict(variant=name,fold=fold,rows=len(va),
                AR=float(signed.mean()),down_AR=float(-actual.mean()),
                accuracy=float(np.mean(up==va.y.to_numpy())),
                up_rate=float(up.mean())))
    folds=pd.DataFrame(rows)
    folds.to_csv(a.outdir/'fold_metrics.csv',index=False)
    summary=folds.groupby('variant').agg(
        mean_AR=('AR','mean'),accuracy=('accuracy','mean'),
        up_fraction=('up_rate','mean')).reset_index()
    summary['wins_over_down']=summary.variant.map({
        v:int((f.AR>f.down_AR).sum()) for v,f in folds.groupby('variant')})
    summary.to_csv(a.outdir/'summary.csv',index=False)
    print(summary.to_string(index=False))
    b=folds[folds.variant.eq('original_E4_14')].set_index('fold')
    n=folds[folds.variant.eq('E4_plus_previous_3days_19')].set_index('fold')
    print('Seven-fold delta AR (19 minus 14), percentage points:',
          (n.AR-b.AR).mean()*100)

if __name__=='__main__':main()
