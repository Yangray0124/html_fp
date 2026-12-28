"""2026-11-16 pre-open forecast using original E7.2 D, no parameter changes."""
import sys,json,re,html
from pathlib import Path
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'experiments'),str(ROOT/'scripts')]
from e7_2_public_futures import public_features,add_public,predict,PUBLIC,LAMBDA,RHO,SOURCE
from e6_0_daily_online import read_inputs,sha
from predict_e7_1 import forecast_frame
from collect_taifex_tx import parse
TARGET=pd.Timestamp('2026-11-16');PRIVATE=ROOT/'data/live/E7.2_forecast_2026-11-16'

def main():
    cfg=json.loads((ROOT/'results/E7.2/config.json').read_text())
    assert LAMBDA==cfg['lambda_value']==1. and RHO==cfg['rho']==.1
    for name in ['experiments/e7_2_public_futures.py','experiments/e7_1_grouped_ridge.py','experiments/e6_0_daily_online.py',str(SOURCE.relative_to(ROOT))]:
        assert sha(ROOT/name)==cfg['source_sha256'][name],name
    cutoff=pd.Timestamp('2026-11-16 08:55',tz='Asia/Taipei')
    current=pd.Timestamp.now(tz='UTC');assert current<cutoff,'This script is for the pre-open run only'
    # Official report explicitly states this Monday-attributed night ended on Saturday.
    page=PRIVATE/'official_session_page.html';pm=json.loads((PRIVATE/'official_session_page_metadata.json').read_text())
    assert sha(page)==pm['sha256'] and pd.Timestamp(pm['downloaded_at_utc'])<current
    text=html.unescape(re.sub('<[^>]+>',' ',page.read_text()));text=re.sub(r'\s+',' ',text)
    assert '2026/11/16' in text and '2026/11/13 15:00~次日05:00' in text
    night_end=pd.Timestamp('2026-11-14 05:00',tz='Asia/Taipei');assert night_end<current<cutoff
    todaypath=PRIVATE/'TX_20261116.csv';meta=json.loads((PRIVATE/'download_metadata.json').read_text())
    assert sha(todaypath)==meta['sha256'] and pd.Timestamp(meta['downloaded_at_utc'])<current
    today=parse(todaypath.read_bytes());assert pd.to_datetime(today['交易日期']).eq(TARGET).all()
    # Enforce source eligibility regardless of what the download might contain.
    today=today[today['交易時段'].eq('盤後')].copy();assert len(today)>0
    priorpath=ROOT/'data/live/E7.2/2026-11-13/TX_20261113.csv'
    prior_meta=json.loads((priorpath.parent/'download_metadata.json').read_text());assert sha(priorpath)==prior_meta['sha256']
    prior=parse(priorpath.read_bytes());assert pd.to_datetime(prior['交易日期']).eq(pd.Timestamp('2026-11-13')).all()
    source=pd.read_csv(SOURCE,dtype=str);assert pd.to_datetime(source['交易日期']).max()==pd.Timestamp('2026-11-12')
    allpublic=pd.concat([source,prior,today],ignore_index=True)
    assert not allpublic.duplicated(['交易日期','契約','到期月份(週別)','交易時段']).any()
    night=public_features(allpublic)
    # Freeze previous historical snapshots; only append the new Nov13 stock/global rows.
    raw,g,ids=read_inputs(ROOT/'data/fin_pred_data.zip',ROOT/'data/1112.zip',pd.Timestamp('2026-11-12'))
    new,ng,newids=read_inputs(ROOT/'data/fin_pred_data.zip',ROOT/'data/1113.zip',pd.Timestamp('2026-11-13'));assert ids==newids
    ri=raw.set_index(['date','stock_id']).sort_index();ni=new.set_index(['date','stock_id']).sort_index();common=ri.index.intersection(ni.index)
    assert len(common)==len(ri);pd.testing.assert_frame_equal(ri.loc[common],ni.loc[common])
    gi=g.set_index('date').sort_index();ngi=ng.set_index('date').sort_index();common_g=gi.index.intersection(ngi.index)
    assert len(common_g)==len(gi);pd.testing.assert_frame_equal(gi.loc[common_g],ngi.loc[common_g])
    raw=pd.concat([raw,new[new.date>raw.date.max()]],ignore_index=True).sort_values(['date','stock_id']).reset_index(drop=True)
    g=pd.concat([g,ng[ng.date>g.date.max()]],ignore_index=True).sort_values('date').reset_index(drop=True)
    assert raw.date.max()==g.date.max()==pd.Timestamp('2026-11-13')
    with threadpool_limits(limits=4):
        tr,te,base=forecast_frame(raw,g,ids,TARGET)
        tr2,te2,base2=forecast_frame(raw,g,ids,TARGET,placeholder=2.)
        pd.testing.assert_frame_equal(tr[base+['y','realized_return']],tr2[base+['y','realized_return']])
        pd.testing.assert_frame_equal(te[base],te2[base]);assert base==base2==cfg['base_features']
        joined,alignment=add_public(pd.concat([tr,te],ignore_index=True),night)
        train=joined[joined.date<TARGET];test=joined[joined.date.eq(TARGET)].set_index('stock_id').loc[ids].reset_index()
        assert test.tx_night_missing.eq(0).all() and test.last_stock_source_date.eq(pd.Timestamp('2026-11-13')).all()
        cols=base+PUBLIC;assert len(cols)==70
        score,beta,cache=predict(train,test,cols);a,b,y,w,penalty=cache
        independent=Ridge(alpha=LAMBDA*w.sum()).fit(a/np.sqrt(penalty),y,sample_weight=w)
        np.testing.assert_allclose(independent.predict(b/np.sqrt(penalty))/100,score,rtol=1e-9,atol=1e-10)
        assert (penalty[-7:]==1).all()
        # Reproduce original D on the last already-opened forecast date.
        rt,replay_te,rb=forecast_frame(raw,g,ids,pd.Timestamp('2026-11-13'))
        replay,_=add_public(pd.concat([rt,replay_te],ignore_index=True),night)
        rs,_,_=predict(replay[replay.date<'2026-11-13'],replay[replay.date.eq('2026-11-13')].set_index('stock_id').loc[ids].reset_index(),rb+PUBLIC)
        old=pd.read_csv(ROOT/'data/live/E7.2/2026-11-13/unscored_predictions.csv',dtype={'id':str})
        old=old[old.strategy.eq('D_public_night')].set_index('id').loc[ids]
        np.testing.assert_allclose(rs,old.score.to_numpy(),rtol=1e-9,atol=1e-10);assert np.array_equal(rs>0,old.prediction)
    names={}
    for line in (ROOT/'docs/TOP50_COMPANIES_TAIEX.md').read_text().splitlines():
        m=re.match(r'\|\s*\d+\s*\|\s*(\d{4})\s*\|\s*([^|]+)',line)
        if m:names[m[1]]=m[2].strip()
    pred=(score>0).astype(int)
    submission=pd.DataFrame({'id':ids,'2026-11-16':pred})
    template=pd.read_csv(ROOT/'data/live/phase2_2026-11-11_E4_HuberLightGBM_12features_NO_US_CLOSE.csv',dtype={'id':str})
    assert template.id.tolist()==ids and len(submission)==submission.id.nunique()==50
    assert np.isfinite(score).all() and submission['2026-11-16'].isin([0,1]).all()
    path=PRIVATE/'prediction_2026-11-16_E7.2_D.csv'
    csv=submission.to_csv(index=False)
    if path.exists():assert path.read_text()==csv,'Refuse to overwrite a different frozen forecast'
    else:path.write_text(csv)
    details=pd.DataFrame({'id':ids,'name':[names[s] for s in ids],'prediction':pred,'predicted_intraday_return_pct':100*score})
    details.to_csv(PRIVATE/'prediction_details.csv',index=False)
    test[['stock_id']+cols].to_csv(PRIVATE/'forecast_features.csv',index=False)
    pd.DataFrame({'feature':cols,'coefficient':beta,'penalty_multiplier':penalty}).to_csv(PRIVATE/'model_coefficients.csv',index=False)
    alignment.to_csv(PRIVATE/'public_alignment.csv',index=False)
    aligned=alignment[alignment.date.eq(TARGET)];assert len(aligned)==1
    generated=datetime.now(timezone.utc);assert pd.Timestamp(generated)<cutoff
    source_paths=[ROOT/'data/fin_pred_data.zip',ROOT/'data/1112.zip',ROOT/'data/1113.zip',SOURCE,priorpath,todaypath,page,Path(__file__),ROOT/'scripts/predict_e7_1.py',ROOT/'experiments/e7_2_public_futures.py',ROOT/'experiments/e7_1_grouped_ridge.py',ROOT/'experiments/e6_0_daily_online.py']
    record=dict(experiment='E7.2',strategy='original_D_public_night',target_date='2026-11-16',
        generated_at_utc=generated.isoformat(),generated_at_taipei=generated.astimezone(ZoneInfo('Asia/Taipei')).isoformat(),status='pre-open forecast saved; no target outcomes read; not submitted to platform',
        train_max_date=str(train.date.max().date()),train_rows=len(train),features=70,lambda_value=LAMBDA,rho_yesterday=RHO,rho_night=1.,time_scale_days=90,
        predicted_up=int(pred.sum()),predicted_down=int(50-pred.sum()),prediction_sha256=sha(path),prediction_path=str(path.relative_to(ROOT)),
        public_target_features=aligned[PUBLIC+['contract','night_source_date','day_source_date']].astype(str).to_dict('records'),
        actual_night_session_start_taipei='2026-11-13T15:00:00+08:00',actual_night_session_end_taipei=night_end.isoformat(),public_download_utc=meta['downloaded_at_utc'],
        official_session_evidence_url=pm['url'],source_sha256={str(p.relative_to(ROOT)):sha(p) for p in source_paths},
        snapshot_policy='Use original 1112 historical rows, append Nov13 only from 1113. Ignore historical placeholder/global additions. Keep original D valid-row training policy; no E7.5 complete-date restriction.',
        checks={'frozen_original_D_implementation':True,'original_D_Nov13_reproduced':True,'synthetic_target_feature_invariance':True,'independent_sklearn_solution':True,
        'strict_stock_and_global_source_date_cutoff':True,'actual_weekend_night_ended_before_download':True,'target_day_session_excluded':True,'preopen_generated_before_0855':True,'50_unique_binary_predictions_template_order':True},
        limitations=['No official Nov16 template supplied; id/date header and row order follow prior user submission and fixed course Top50.',
        'Teacher indicator/global publication provenance and historical snapshot revision caveats remain; current target public snapshot was actually downloaded before the forecast.',
        'No Nov16 labels loaded or scored. Platform submission not performed.'])
    (PRIVATE/'metadata.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    (ROOT/'results/E7.2/forecast_2026-11-16_metadata.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:record[k] for k in ['generated_at_taipei','train_max_date','train_rows','predicted_up','predicted_down','prediction_sha256']},indent=2))
    print(details.to_string(index=False))

if __name__=='__main__':main()
