"""Fixed C/D Nov23 retrospective replay. Target outcomes excluded from fit/features."""
import json,sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'scripts'),str(ROOT/'experiments')]
from forecast_nov18 import teacher,prior_public
from predict_e7_1 import forecast_frame,fit_predict
from predict_nov18_D_us2_aligned import align,US2
from e6_0_daily_online import read_inputs,sha
from e7_2_public_futures import public_features,add_public,predict,PUBLIC
from collect_taifex_tx import parse
T=pd.Timestamp('2026-11-23');LAST=pd.Timestamp('2026-11-20')
P=ROOT/'data/live/E7.7_replay_2026-11-23';O=ROOT/'results/E7.7/2026-11-23_replay'
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def frames(raw,g,ids,pub,t,aligned=True,value=1.):
 tr,te,base=forecast_frame(raw,g,ids,t,value)
 d,m=add_public(pd.concat([tr,te],ignore_index=True),public_features(pub))
 if aligned:d,audit=align(d,g)
 return d[d.date<t],d[d.date.eq(t)].set_index('stock_id').loc[ids].reset_index(),base,m

def main():
 O.mkdir(parents=True,exist_ok=True)
 raw,g,ids,_,_=teacher();new,ng,ni=read_inputs(ROOT/'data/fin_pred_data.zip',P/'teacher_1123.zip',T);assert ids==ni
 for a,b,keys in [(raw,new,['date','stock_id']),(g,ng,['date'])]:
  a=a.set_index(keys);b=b.set_index(keys);ix=a.index.intersection(b.index);assert len(ix)==len(a);pd.testing.assert_frame_equal(a.loc[ix],b.loc[ix])
 extra=new[new.date.gt(raw.date.max())&new.date.lt(T)].copy()
 assert extra.groupby('date').size().to_dict()=={pd.Timestamp(d):50 for d in ['2026-11-18','2026-11-19','2026-11-20']}
 assert extra[['etl:adj_open','etl:adj_close']].gt(0).all().all() and extra.y.eq(extra['etl:adj_close'].gt(extra['etl:adj_open']).astype(int)).all()
 raw=pd.concat([raw,extra],ignore_index=True).sort_values(['date','stock_id']).reset_index(drop=True)
 g=pd.concat([g,ng[ng.date.gt(g.date.max())]],ignore_index=True).sort_values('date').reset_index(drop=True)
 assert raw.date.max()==LAST
 # Target global values other than the two verified US closes never enter features.
 for key,source in [('nasdaq','^IXIC'),('sp500','^GSPC')]:
  q=json.loads((P/f'{key}.json').read_text())['chart']['result'][0]
  lookup={str(pd.Timestamp(t,unit='s',tz='UTC').tz_convert('America/New_York').date()):c for t,c in zip(q['timestamp'],q['indicators']['quote'][0]['close'])}
  np.testing.assert_allclose(g.loc[g.date.eq(T),source].iloc[0],lookup['2026-11-20'],atol=.01,rtol=1e-8)
 pub,paths=prior_public();md=json.loads((ROOT/'data/live/E7.2_forecast_2026-11-18/metadata.json').read_text())
 for p,h in md['source_sha256'].items():
  if '/E7.2_forecast_2026-11-18/TX_' in p:
   path=ROOT/p;assert sha(path)==h;x=parse(path.read_bytes());session='一般' if 'TX_20261117_' in p else '盤後';pub=pd.concat([pub,x[x['交易時段'].eq(session)]],ignore_index=True);paths.append(path)
 downloaded=parse((P/'TX_20261118_20261123.csv').read_bytes());dates=pd.to_datetime(downloaded['交易日期'])
 assert dates.between(pd.Timestamp('2026-11-18'),T).all()
 keep=(dates.gt(pd.Timestamp('2026-11-18'))|(dates.eq(pd.Timestamp('2026-11-18'))&downloaded['交易時段'].eq('一般')))&(dates.lt(T)|downloaded['交易時段'].eq('盤後'))
 pub=pd.concat([pub,downloaded[keep]],ignore_index=True)
 assert not ((pd.to_datetime(pub['交易日期'])>=T)&pub['交易時段'].eq('一般')).any()
 scoremap={};coeff={};checks={}
 with threadpool_limits(limits=4):
  # Reproduce both actual pre-open Nov18 E7.7 forecasts, using their original inputs.
  tr,te,base,_=frames(raw,g,ids,pub,pd.Timestamp('2026-11-18'))
  for mode in ['C','D']:
   cols=base if mode=='C' else base+PUBLIC;s,_,_=predict(tr,te,cols)
   f='C_prediction_details.csv' if mode=='C' else 'prediction_details.csv'
   saved=pd.read_csv(ROOT/'data/live/E7.7_forecast_2026-11-18'/f,dtype={'id':str}).set_index('id').loc[ids]
   np.testing.assert_allclose(s*100,saved.predicted_intraday_return_pct,rtol=1e-9,atol=1e-9)
  checks['Nov18_recorded_E7_7_C_D_scores_reproduced']=True
  for aligned in [True,False]:
   tr,te,base,m=frames(raw,g,ids,pub,T,aligned)
   assert tr.date.max()==LAST and len(tr)==83524 and len(base)==63 and te.tx_night_missing.eq(0).all()
   alttr,altte,_,_=frames(raw,g,ids,pub,T,aligned,2.)
   cols=base+PUBLIC;pd.testing.assert_frame_equal(tr[cols+['y','realized_return']],alttr[cols+['y','realized_return']]);pd.testing.assert_frame_equal(te[cols],altte[cols])
   if aligned:
    target_features=te;alignment=m
    badg=g.copy();badg.loc[badg.date.eq(T),[c for c in g if c not in ['date','^IXIC','^GSPC']]]=999999.
    future=badg.tail(1).copy();future['date']=T+pd.Timedelta(days=1);future[['^IXIC','^GSPC']]=999999.
    _,changed,_,_=frames(raw,pd.concat([badg,future],ignore_index=True),ids,pub,T)
    pd.testing.assert_frame_equal(te[cols],changed[cols])
    # Include and perturb target daytime futures: neither can affect target night features.
    day=downloaded[dates.eq(T)&downloaded['交易時段'].eq('一般')].copy();assert len(day)>0
    day.loc[:,['開盤價','最高價','最低價','收盤價','成交量']]='999999'
    _,changed,_,_=frames(raw,g,ids,pd.concat([pub,day],ignore_index=True),T)
    pd.testing.assert_frame_equal(te[cols],changed[cols])
   for mode in ['C','D']:
    name=f'{mode}_US2_aligned' if aligned else f'{mode}_legacy'
    cols=base if mode=='C' else base+PUBLIC
    score,beta,(a,b,y,w,pen)=predict(tr,te,cols)
    independent=Ridge(alpha=w.sum()).fit(a/np.sqrt(pen),y,sample_weight=w)
    np.testing.assert_allclose(independent.predict(b/np.sqrt(pen))/100,score,rtol=1e-9,atol=1e-10)
    assert np.isfinite(score).all();scoremap[name]=score;coeff[name]=dict(zip(cols,beta))
    pd.DataFrame({'id':ids,str(T.date()):(score>0).astype(int)}).to_csv(P/f'retrospective_prediction_2026-11-23_{name}.csv',index=False)
    print('FIT',name,'UP',int((score>0).sum()),'mean prediction pct',100*float(score.mean()),flush=True)
 checks.update(target_placeholder_invariance=True,unavailable_target_global_and_future_US_invariance=True,target_day_futures_excluded_and_mutation_invariant=True,independent_sklearn_all_four=True,training_strictly_before_target=True,US2_matches_US_Nov20_close=True)
 # Scoring is downstream of all four fits and prediction-file creation.
 actual=new[new.date.eq(T)].set_index('stock_id').loc[ids];r=100*(actual['etl:adj_close']/actual['etl:adj_open']-1);y=actual.y.astype(int).to_numpy()
 assert actual[['etl:adj_open','etl:adj_close']].gt(0).all().all() and np.array_equal(y,(r>0).astype(int))
 public=pd.read_csv(ROOT/'data/live/market_2026-11-23_public/actual_50stocks.csv',dtype={'id':str}).set_index('id').loc[ids]
 assert np.array_equal(y,public.actual_up);diff=float(np.abs(r.to_numpy()-public.intraday_return_pct.to_numpy()).max())
 rows=[];details=pd.DataFrame({'id':ids,'name':public.name.to_numpy(),'actual':y,'actual_return_pct':r.to_numpy()})
 for name,score in {**scoremap,'AlwaysUp':np.ones(50),'AlwaysDown':-np.ones(50)}.items():
  pred=(score>0).astype(int);ar=(2*pred-1)*r.to_numpy()
  rows.append(dict(strategy=name,predicted_up=int(pred.sum()),correct=int((pred==y).sum()),accuracy_pct=100*float((pred==y).mean()),AR_pct=float(ar.mean()),TP=int(((pred==1)&(y==1)).sum()),FP=int(((pred==1)&(y==0)).sum()),FN=int(((pred==0)&(y==1)).sum()),TN=int(((pred==0)&(y==0)).sum())))
  details[name+'_prediction']=pred;details[name+'_AR_contribution_pp']=ar/50
  if name in scoremap:details[name+'_predicted_return_pct']=100*score
 details.to_csv(P/'scored_50stocks.csv',index=False);target_features[['stock_id']+base+PUBLIC].to_csv(P/'forecast_features.csv',index=False);alignment.to_csv(P/'public_alignment.csv',index=False);dump(P/'coefficients.json',coeff)
 pd.DataFrame(rows).to_csv(O/'summary.csv',index=False)
 paths += [P/'teacher_1123.zip',P/'TX_20261118_20261123.csv',P/'nasdaq.json',P/'sp500.json',Path(__file__),ROOT/'scripts/predict_nov18_D_us2_aligned.py',ROOT/'scripts/predict_e7_1.py',ROOT/'experiments/e7_2_public_futures.py',ROOT/'experiments/e7_1_grouped_ridge.py']
 hashes={**md['source_sha256'],**{str(p.relative_to(ROOT)):sha(p) for p in paths}}
 # Verify frozen dependency hashes rather than silently accepting changed code/data.
 for p,h in hashes.items():assert sha(ROOT/p)==h,p
 record=dict(experiment='E7.7 fixed-setting retrospective extension',date=str(T.date()),generated_at_taipei=pd.Timestamp.now(tz='Asia/Taipei').isoformat(),status='Post-outcome retrospective evaluation; not a pre-open submission',train_rows=83524,train_max_date=str(LAST.date()),features={'C':63,'D':70},parameters={'lambda':1,'rho_yesterday':.1,'rho_other_and_night':1,'time_weight_scale_days':90},actual={'up':int(y.sum()),'down':int((r<0).sum()),'flat':int((r==0).sum()),'mean_return_pct':float(r.mean())},models=rows,max_teacher_public_return_difference_pp=diff,night_target=alignment[alignment.date.eq(T)].astype(str).to_dict('records'),US2_target_features=target_features[US2].iloc[0].to_dict(),checks=checks,source_sha256=hashes,prediction_sha256={p.name:sha(p) for p in P.glob('retrospective_prediction*.csv')},limitations=['Nov23 answers were already inspected before this fixed-setting replay; no pristine test or real-time submission claim.','Downloaded teacher and futures snapshots are post-close; historical release/revision provenance is not fully audited.','Target US2 values match US Nov20 closes; other global features strictly use earlier teacher dates, retaining legacy VIX semantics.','No hyperparameter tuning or strategy selection based on this date. Legacy controls are original morning C/D, not evening C with an extra US cutoff.'])
 dump(O/'summary.json',record);print(pd.DataFrame(rows).to_string(index=False),flush=True);print('NIGHT',record['night_target']);print('TEACHER_PUBLIC_DELTA',diff)
if __name__=='__main__':main()
