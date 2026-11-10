"""Recompute TAIEX co-movement for the course Top50@Y, 2020–2025.

Run:
  python scripts/analyze_top50_taiex.py --zip fin_pred_data.zip

Uses the course ZIP and the repository's company-name CSV as a name lookup.
Daily paired CLOSE-TO-CLOSE returns (stock adjusted close, ^TWII index close).
Contemporaneous correlations are NOT next-day predictive signals or index
weights. Do not use target-date index close for a pre-09:00 prediction.
"""
from __future__ import annotations
import argparse, io, json, zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--zip',type=Path,default=Path('fin_pred_data.zip'))
    p.add_argument('--outdir',type=Path,default=Path('results/Top50'))
    args=p.parse_args();args.outdir.mkdir(parents=True,exist_ok=True)
    existing=args.outdir/'top50_taiex_daily_correlation_2020_2025.csv'
    names=pd.read_csv(existing,dtype={'code':str}).set_index('code')[
        ['company','industry_group','market']]
    with zipfile.ZipFile(args.zip) as z:
        codes=json.loads(z.read('data/info.json'))['Top50@Y']
        global_=pd.read_csv(io.BytesIO(z.read('data/global/global_data.csv')),
                             parse_dates=['date']).sort_values('date')
        global_=global_[global_.date<'2026-01-01'][['date','^TWII']].copy()
        global_['index_return']=global_['^TWII'].pct_change(fill_method=None)
        results=[]
        for i,code in enumerate(codes,1):
            d=pd.read_csv(io.BytesIO(z.read(f'data/market/{code}.csv')),
                           parse_dates=['date']).sort_values('date')
            d=d[d.date<'2026-01-01'][['date','etl:adj_close']].copy()
            d['stock_return']=d['etl:adj_close'].pct_change(fill_method=None)
            joined=d.merge(global_[['date','index_return']],on='date').dropna()
            joined=joined[np.isfinite(joined.stock_return)&np.isfinite(joined.index_return)]
            results.append({
                'rank_in_Top50':i,'code':code,
                'company':names.loc[code,'company'],
                'industry_group':names.loc[code,'industry_group'],
                'market':names.loc[code,'market'],
                'n_aligned_dates':len(joined),
                'pearson_corr_2020_2025':joined.stock_return.corr(joined.index_return),
                'beta_2020_2025':joined.stock_return.cov(joined.index_return)/joined.index_return.var()
            })
    result=pd.DataFrame(results)
    result.to_csv(args.outdir/'top50_taiex_recomputed.csv',index=False,encoding='utf-8-sig')
    # ASCII ticker labels keep charts portable without bundling copyrighted fonts.
    ordered=result.sort_values('pearson_corr_2020_2025')
    fig,ax=plt.subplots(figsize=(10,14))
    ax.barh(ordered.code,ordered.pearson_corr_2020_2025)
    ax.set(xlabel='Pearson correlation of daily close-to-close returns',
           title='Top50@Y vs TAIEX, 2020-2025')
    ax.grid(axis='x',alpha=.2)
    fig.tight_layout();fig.savefig(args.outdir/'top50_taiex_recomputed.svg')
    plt.close(fig)
    print(result[['code','company','n_aligned_dates',
                  'pearson_corr_2020_2025','beta_2020_2025']].to_string(index=False))
if __name__=='__main__':main()
