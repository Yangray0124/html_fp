"""Score the immutable saved E7.1 Nov13 forecast; never fit a model."""
import hashlib,io,json,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    private=ROOT/'data/live/E7.1_forecast_2026-11-13';out=ROOT/'results/E7.1/2026-11-13';out.mkdir(parents=True,exist_ok=True)
    meta=json.loads((private/'metadata.json').read_text());predpath=private/'prediction_2026-11-13_E7.1_C_lambda1_rho0.1.csv'
    assert sha(predpath)==meta['prediction_sha256'],'Saved prediction changed'
    pred=pd.read_csv(predpath,dtype={'id':str});assert pred.columns.tolist()==['id','2026-11-13']
    with zipfile.ZipFile(ROOT/'data/fin_pred_data.zip') as z:ids=list(map(str,json.loads(z.read('data/info.json'))['Top50@Y']))
    assert pred.id.tolist()==ids and pred.id.nunique()==50 and pred['2026-11-13'].isin([0,1]).all()
    changes=[];rows=[]
    with zipfile.ZipFile(ROOT/'data/1112.zip') as old,zipfile.ZipFile(ROOT/'data/1113.zip') as new:
        for filename in old.namelist():
            if not filename.endswith('.csv'):continue
            a=pd.read_csv(io.BytesIO(old.read(filename))).set_index('date');b=pd.read_csv(io.BytesIO(new.read(filename))).set_index('date')
            assert not a.index.duplicated().any() and not b.index.duplicated().any()
            assert a.columns.equals(b.columns)
            b=b.reindex(a.index);diff=~(a.eq(b)|(a.isna()&b.isna()))
            if diff.any().any():changes.append(dict(file=filename,changed_cells=int(diff.sum().sum()),dates=list(a.index[diff.any(axis=1)])))
        for sid in ids:
            d=pd.read_csv(io.BytesIO(new.read(f'data/market/{sid}.csv')));t=d[d.date.eq('2026-11-13')]
            assert len(t)==1
            row=t.iloc[0];o=float(row['etl:adj_open']);c=float(row['etl:adj_close'])
            assert np.isfinite([o,c]).all() and min(o,c)>0
            y=int(c>o);assert y==row.y
            h=pd.read_csv(io.BytesIO(old.read(f'data/market/{sid}.csv')))
            h=h[(h.date<'2026-11-13')&h['etl:adj_open'].gt(0)&h['etl:adj_close'].gt(0)].sort_values('date')
            yesterday=h.iloc[-1];assert yesterday.date=='2026-11-12'
            rows.append(dict(id=sid,actual_open=o,actual_close=c,actual=y,realized_return=c/o-1,
                             yesterday=int(yesterday['etl:adj_close']>yesterday['etl:adj_open'])))
    d=pred.rename(columns={'2026-11-13':'prediction'}).merge(pd.DataFrame(rows),on='id',validate='one_to_one')
    names=pd.read_csv(private/'prediction_details.csv',dtype={'id':str})[['id','name','predicted_intraday_return_pct']]
    d=d.merge(names,on='id',validate='one_to_one');d['actual_return_pct']=100*d.realized_return
    d['correct']=d.prediction.eq(d.actual);d['signed_contribution_pct']=100*(2*d.prediction-1)*d.realized_return
    d['contribution_to_daily_AR_pp']=d.signed_contribution_pct/50
    d['gain_vs_always_down_pp']=100*2*d.prediction*d.realized_return/50
    d.to_csv(private/'scored_predictions.csv',index=False)
    summaries=[]
    for name,p in [('E7.1_C_lambda1_rho0.1',d.prediction),('AlwaysDown',np.zeros(50,int)),('AlwaysUp',np.ones(50,int)),('Yesterday',d.yesterday),('ReverseYesterday',1-d.yesterday)]:
        p=np.asarray(p);r=d.realized_return.to_numpy();actual=d.actual.to_numpy()
        summaries.append(dict(strategy=name,date='2026-11-13',stocks=50,predicted_up=int(p.sum()),correct=int((p==actual).sum()),
            accuracy_pct=float(100*np.mean(p==actual)),AR_pct=float(100*np.mean((2*p-1)*r)),
            TP=int(((p==1)&(actual==1)).sum()),FP=int(((p==1)&(actual==0)).sum()),FN=int(((p==0)&(actual==1)).sum()),TN=int(((p==0)&(actual==0)).sum())))
    summary=pd.DataFrame(summaries);summary.to_csv(out/'summary.csv',index=False)
    main_score=summary.iloc[0]
    prior=pd.read_csv(ROOT/'results/E7.1/summary.csv');prior=prior[prior.strategy.eq('C_lambda1_rho0.1')].iloc[0]
    cumulative=dict(strategy='C_lambda1_rho0.1',days=int(prior.days+1),stockdays=int(prior.stockdays+50),
        correct_stockdays=int(prior.correct_stockdays+main_score.correct),
        accuracy_pct=100*(prior.correct_stockdays+main_score.correct)/(prior.stockdays+50),
        sum_daily_AR_pct=float(prior.sum_daily_AR_pct+main_score.AR_pct),
        mean_AR_pct=float((prior.sum_daily_AR_pct+main_score.AR_pct)/(prior.days+1)),
        positive_AR_days=int(prior.positive_AR_days+(main_score.AR_pct>0)))
    pd.DataFrame([cumulative]).to_csv(out/'selected_strategy_cumulative.csv',index=False)
    audit=dict(target_date='2026-11-13',actual_up=int((d.realized_return>0).sum()),actual_down=int((d.realized_return<0).sum()),actual_flat=int((d.realized_return==0).sum()),
        mean_intraday_return_pct=float(100*d.realized_return.mean()),prediction_sha256=sha(predpath),
        forecast_generated_at_utc=meta['generated_at_utc'],source_sha256={p:sha(ROOT/p) for p in ['data/1112.zip','data/1113.zip','scripts/score_e7_1_nov13.py']},
        historical_snapshot_revisions=changes,checks={'prediction_hash_unchanged':True,'50_unique_targets':True,'positive_finite_prices':True,'labels_equal_close_gt_open':True},
        assessment='Saved forecast generated on Nov14 before new archive was inspected; retrospective outcome-unseen comparison, not a pre-open live forecast. Nov13 now opened. No refit or tuning.',
        cumulative=cumulative)
    assert np.isclose(summary.loc[summary.strategy.eq('AlwaysDown'),'AR_pct'].iloc[0],-summary.loc[summary.strategy.eq('AlwaysUp'),'AR_pct'].iloc[0])
    assert np.isclose(d.contribution_to_daily_AR_pp.sum(),main_score.AR_pct)
    (out/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(audit,ensure_ascii=False,indent=2));print(summary.to_string(index=False))
    print('SEVEN UP CALLS');print(d[d.prediction.eq(1)][['id','name','actual_return_pct','correct','gain_vs_always_down_pp']].to_string(index=False))
    print('LARGEST ERRORS');print(d[~d.correct].sort_values('signed_contribution_pct').head(10)[['id','name','prediction','actual_return_pct','contribution_to_daily_AR_pp']].to_string(index=False))

if __name__=='__main__':main()
