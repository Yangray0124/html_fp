"""E0.3: previous direction from the same calendar date three months ago.

If the exact anniversary was a weekend or holiday, use that stock's last
available trading day ON OR BEFORE the anniversary (never a future row).
No fitting, no hyperparameter tuning, no lookahead. Re-run from repo root:
  python experiments/e0_3_follow_three_months.py --zip fin_pred_data.zip
The 2026 Jun-Aug period was already opened for E0.1/E0.2; report only.
"""
from __future__ import annotations
import argparse,io,json,zipfile
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def load(zip_path):
    parts=[]
    with zipfile.ZipFile(zip_path) as z:
        ids=json.loads(z.read('data/info.json'))['Top50@Y']
        for code in ids:
            d=pd.read_csv(io.BytesIO(z.read(f'data/market/{code}.csv')),parse_dates=['date']).sort_values('date')
            past=d[['date','y']].dropna(subset=['y']).rename(columns={'date':'match_date','y':'three_months_up'})
            d=d.copy()
            d['three_months_ago']=d.date-pd.DateOffset(months=3)
            d['yesterday_up']=d.y.shift(1)
            d=pd.merge_asof(d.sort_values('three_months_ago'),past.sort_values('match_date'),left_on='three_months_ago',right_on='match_date',direction='backward')
            d['realized_return']=d['etl:adj_close']/d['etl:adj_open']-1
            d['stock_id']=code
            parts.append(d[['date','stock_id','y','three_months_up','yesterday_up','realized_return']])
    return pd.concat(parts,ignore_index=True).dropna(subset=['y','three_months_up','yesterday_up','realized_return']).sort_values(['date','stock_id'])

def metric(df,label):
    r=df.realized_return.to_numpy(dtype=float);y=df.y.to_numpy(dtype=int)
    d={'period':label,'rows':len(df),'days':df.date.nunique(),'actual_up_rate':y.mean(),'always_down_AR':-r.mean(),'always_down_accuracy':(y==0).mean()}
    for col,name in [('three_months_up','three_months'),('yesterday_up','yesterday')]:
        p=df[col].to_numpy(dtype=int)
        d[name+'_accuracy']=(p==y).mean()
        d[name+'_signed_AR']=np.mean((2*p-1)*r)
        d[name+'_buy_cash_return']=np.mean(p*r)
        d[name+'_buy_trade_fraction']=p.mean()
        d[name+'_conditional_buy_return']=r[p==1].mean() if (p==1).any() else np.nan
    return d

def plot(df,outdir):
    x=df.copy()
    for col,p in [('three_months_signed','three_months_up'),('yesterday_signed','yesterday_up')]:
        x[col]=(2*x[p]-1)*x.realized_return
    for col,p in [('three_months_buy','three_months_up'),('yesterday_buy','yesterday_up')]:
        x[col]=x[p]*x.realized_return
    x['always_down']=-x.realized_return
    for name,begin,end in [('dev_2020_2025','2020-04-01','2026-01-01'),('opened_test_2026_06_08','2026-06-01','2026-09-01')]:
        a=x[(x.date>=begin)&(x.date<end)]
        daily=a.groupby('date')[['three_months_signed','yesterday_signed','three_months_buy','yesterday_buy','always_down']].mean()
        wealth=(1+daily).cumprod()
        fig,ax=plt.subplots(figsize=(11.5,5.5))
        for c,label in [('three_months_signed','3 months ago: signed'),('yesterday_signed','Yesterday: signed'),('three_months_buy','3 months ago: buy/cash'),('yesterday_buy','Yesterday: buy/cash'),('always_down','Always Down')]:
            ax.plot(wealth.index,wealth[c],label=label,lw=1.8)
        ax.axhline(1,ls='--',color='gray',lw=0.8)
        ax.set(title=f'E0.3 - {name}',xlabel='Date',ylabel='Illustrative account value, initial = 1')
        ax.legend(fontsize=8);ax.grid(alpha=.2);fig.tight_layout()
        fig.savefig(outdir/f'equity_{name}.svg')
        fig.savefig(outdir/f'equity_{name}.png',dpi=160)
        plt.close(fig)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--zip',type=Path,default=Path('fin_pred_data.zip'))
    ap.add_argument('--outdir',type=Path,default=Path('results/E0.3'))
    args=ap.parse_args();args.outdir.mkdir(parents=True,exist_ok=True)
    df=load(args.zip)
    groups={
        'dev_2020_2025':df[df.date<'2026-01-01'],
        'dev_2021_2025':df[(df.date>='2021-01-01')&(df.date<'2026-01-01')],
        'dev_2026_01_05':df[(df.date>='2026-01-01')&(df.date<'2026-06-01')],
        'opened_test_2026_06_08':df[(df.date>='2026-06-01')&(df.date<'2026-09-01')],
    }
    for year in range(2020,2026):groups[str(year)]=df[df.date.dt.year==year]
    pd.DataFrame([metric(v,k) for k,v in groups.items()]).to_csv(args.outdir/'period_metrics.csv',index=False)
    (args.outdir/'config.json').write_text(json.dumps({
        'id':'E0.3','rule':'target date minus 3 calendar months, fallback latest earlier stock trading session',
        'training':'none','comparison':'E0.1 yesterday on same matched rows',
        'opened_test':'2026 Jun-Aug (already inspected in E0.1/E0.2)',
        'cautions':['no fees/slippage','no short-sale restriction applied','not genuine fresh test'],
    },indent=2),encoding='utf8')
    plot(df,args.outdir)
    print(pd.read_csv(args.outdir/'period_metrics.csv').to_string(index=False))
if __name__=='__main__':main()
