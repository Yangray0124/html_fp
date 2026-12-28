"""E7.4: fixed yesterday penalty, five night penalties; separate dev/Nov13 stages."""
import argparse, io, json, sys, zipfile
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.linalg import solve
from sklearn.linear_model import Ridge
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'experiments'), str(ROOT / 'scripts')]
from e7_1_grouped_ridge import features, prepare, YESTERDAY
from e7_2_public_futures import public_features, add_public, PUBLIC, SOURCE
from e6_0_daily_online import read_inputs, time_weights, summarize, sha
from predict_e7_1 import forecast_frame
from collect_taifex_tx import parse

OUT = ROOT / 'results/E7.4'
PRIVATE = ROOT / 'data/live/E7.4'
RHOS = [1., .3, .1, .03, .01]
LAMBDA = 1.
RHO_Y = .1

def stamp():
    return datetime.now(timezone.utc).isoformat()

def save_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')

def name(rho):
    return f'D_rhoN{rho:g}'

def inputs():
    return read_inputs(ROOT/'data/fin_pred_data.zip', ROOT/'data/1112.zip', pd.Timestamp('2026-11-12'))

def frozen_dependencies():
    cfg = json.loads((ROOT/'results/E7.2/config.json').read_text())
    for p in ['experiments/e7_2_public_futures.py', 'experiments/e7_1_grouped_ridge.py', 'experiments/e6_0_daily_online.py', str(SOURCE.relative_to(ROOT))]:
        assert sha(ROOT/p) == cfg['source_sha256'][p], f'Frozen D dependency changed: {p}'
    return cfg

def fit_grid(tr, te, cols, independent=False):
    assert tr.date.max() < te.date.iloc[0] and len(te) == 50
    assert cols[:len(YESTERDAY)] == YESTERDAY and cols[-len(PUBLIC):] == PUBLIC
    w = time_weights(tr.date, te.date.iloc[0], 90)
    a, b = prepare(tr, te, cols, w)
    y = 100 * tr.realized_return.to_numpy()
    ym = np.average(y, weights=w)
    gram = a.T @ (w[:, None]*a) / w.sum()
    rhs = a.T @ (w*(y-ym)) / w.sum()
    masks = {'yesterday': np.array([c in YESTERDAY for c in cols]), 'night': np.array([c in PUBLIC for c in cols])}
    masks['other'] = ~(masks['yesterday'] | masks['night'])
    assert all(sum(m[c] for m in masks.values()) == 1 for c in range(len(cols)))
    results = []
    for rho in RHOS:
        penalty = np.ones(len(cols))
        penalty[masks['yesterday']] = RHO_Y
        penalty[masks['night']] = rho
        beta = solve(gram + LAMBDA*np.diag(penalty), rhs, assume_a='pos')
        score = (ym + b @ beta)/100
        if independent:
            root = np.sqrt(penalty)
            check = Ridge(alpha=LAMBDA*w.sum()).fit(a/root, y, sample_weight=w)
            np.testing.assert_allclose(check.predict(b/root)/100, score, rtol=1e-9, atol=1e-10)
        x = te[['date', 'stock_id']].copy()
        x['strategy'] = name(rho)
        x['score'] = score
        x['pred'] = (score > 0).astype(int)
        x['intercept_pct'] = ym
        diag = dict(strategy=name(rho), date=str(te.date.iloc[0].date()), rho_night=rho)
        for group, mask in masks.items():
            x[group+'_contribution_pct'] = b[:, mask] @ beta[mask]
            diag[group+'_coef_l2'] = float(np.linalg.norm(beta[mask]))
            diag[group+'_train_signal_std_pct'] = float(np.sqrt(np.average((a[:, mask] @ beta[mask])**2, weights=w)))
        np.testing.assert_allclose(x[['intercept_pct','yesterday_contribution_pct','night_contribution_pct','other_contribution_pct']].sum(axis=1), score*100, atol=1e-10)
        results.append((x, diag))
    # Less night shrinkage cannot decrease that group's coefficient norm at a fixed fit.
    norms = [d['night_coef_l2'] for _, d in results]
    assert np.all(np.diff(norms) >= -1e-9)
    return results

def verify_scores(p):
    assert not p.duplicated(['strategy','date','stock_id']).any()
    assert p.groupby(['strategy','date']).size().eq(50).all()
    assert np.isfinite(p[['score','realized_return']]).all().all()
    daily, summary, monthly = summarize(p)
    for row in summary.itertuples():
        x = p[p.strategy.eq(row.strategy)]
        pnl = np.where(x.pred.eq(1), x.realized_return, -x.realized_return)
        np.testing.assert_allclose(row.mean_AR_pct, 100*np.mean(pnl), atol=1e-12)
        assert row.correct_stockdays == int(x.pred.eq(x.y).sum())
    return daily, summary, monthly

def develop():
    prior_cfg = frozen_dependencies()
    paths = [ROOT/'data/fin_pred_data.zip', ROOT/'data/1112.zip', SOURCE, Path(__file__), ROOT/'scripts/predict_e7_1.py', ROOT/'experiments/e7_2_public_futures.py', ROOT/'experiments/e7_1_grouped_ridge.py', ROOT/'experiments/e6_0_daily_online.py']
    cfg = dict(experiment='E7.4', started_utc=stamp(), completed=False, lambda_value=LAMBDA, rho_yesterday=RHO_Y, rho_night_grid=RHOS,
               scale_days=90, stage='48-day opened development selection; Nov13 excluded from this process',
               selection_rule='Max 48-day mean signed AR; exact ties prefer larger rho_night. No selection using Nov13.',
               objective='mean_time_weighted_MSE(100*r) + lambda*(rhoY*sum(betaY^2)+rhoN*sum(betaN^2)+sum(betaOther^2))',
               limitations=['Sep1-Nov12 already inspected development data. Nov13 also previously opened, not a pristine test.',
                            'Official night end bounds precede target 08:55; original publication/revision snapshots remain unaudited.',
                            'Smaller penalty permits larger coefficients, not a guaranteed positive/night-dominant prediction. No news.'],
               source_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths})
    save_json(OUT/'config.json', cfg)
    raw, g, ids = inputs()
    data, basecols, audit = features(raw, g)
    assert basecols == prior_cfg['base_features']
    source = pd.read_csv(SOURCE, dtype=str)
    assert pd.to_datetime(source['交易日期']).max() <= pd.Timestamp('2026-11-12')
    night = public_features(source)
    data, alignment = add_public(data, night)
    cols = basecols + PUBLIC
    dates = sorted(data.loc[data.date >= '2026-09-01','date'].unique())
    assert len(dates) == 48 and pd.Timestamp(dates[-1]) == pd.Timestamp('2026-11-12')
    assert alignment[alignment.date.isin(dates)].tx_night_missing.eq(0).all()
    all_predictions, diagnostics, logs = [], [], []
    with threadpool_limits(limits=4):
        for i, date in enumerate(dates):
            date = pd.Timestamp(date)
            tr, te = data[data.date < date], data[data.date.eq(date)]
            assert set(te.stock_id) == set(ids)
            for p, d in fit_grid(tr, te, cols, independent=(i == 0)):
                p = p.merge(te[['date','stock_id','y','realized_return']], on=['date','stock_id'], validate='one_to_one')
                all_predictions.append(p)
                diagnostics.append(d)
                logs.append(dict(strategy=d['strategy'],date=str(date.date()),train_rows=len(tr),train_max_date=str(tr.date.max().date())))
            print(f'DAY {i+1}/48 {date.date()} train={len(tr)}', flush=True)
    p = pd.concat(all_predictions, ignore_index=True)
    old = pd.read_csv(ROOT/'data/live/E7.2/evaluation/stockday_predictions.csv', dtype={'stock_id':str}, parse_dates=['date'])
    old = old[old.strategy.eq('D_public_night')].sort_values(['date','stock_id'])
    control = p[p.strategy.eq(name(1))].sort_values(['date','stock_id'])
    np.testing.assert_allclose(control.score.to_numpy(), old.score.to_numpy(), rtol=1e-9, atol=1e-10)
    assert np.array_equal(control.pred, old.pred)
    daily, summary, monthly = verify_scores(p)
    summary['rho_night'] = summary.strategy.map({name(r):r for r in RHOS})
    summary = summary.sort_values(['mean_AR_pct','rho_night'], ascending=[False,False])
    winner = summary.iloc[0]
    p.to_csv(PRIVATE/'stockday_predictions.csv', index=False)
    daily.to_csv(PRIVATE/'daily_metrics.csv', index=False)
    pd.DataFrame(logs).to_csv(PRIVATE/'fit_log.csv', index=False)
    pd.DataFrame(diagnostics).to_csv(PRIVATE/'group_diagnostics.csv', index=False)
    pd.DataFrame(diagnostics).groupby('strategy').mean(numeric_only=True).to_csv(OUT/'group_diagnostics_summary.csv')
    summary.to_csv(OUT/'summary.csv', index=False)
    monthly.to_csv(OUT/'monthly_summary.csv', index=False)
    selection = dict(experiment='E7.4',selected_at_utc=stamp(),strategy=winner.strategy,rho_night=float(winner.rho_night),
                     lambda_value=LAMBDA,rho_yesterday=RHO_Y,development_days=48,development_end='2026-11-12',mean_AR_pct=float(winner.mean_AR_pct),
                     rule=cfg['selection_rule'],summary_sha256=sha(OUT/'summary.csv'),code_sha256=sha(Path(__file__)),nov13_used_for_selection=False)
    save_json(OUT/'selection.json', selection)
    pivot = daily.pivot(index='date',columns='strategy',values='ar')
    rng = np.random.default_rng(20261114); n = len(pivot)
    starts = rng.integers(0,n,size=(3000,(n+4)//5)); idx = ((starts[:,:,None]+np.arange(5))%n).reshape(3000,-1)[:,:n]
    comparisons = []
    for rho in RHOS:
        delta = 100*(pivot[name(rho)]-pivot[name(1)])
        lo, hi = np.quantile(delta.to_numpy()[idx].mean(axis=1),[.025,.975])
        largest = delta.idxmax()
        comparisons.append(dict(strategy=name(rho),baseline=name(1),mean_delta_pp=float(delta.mean()),sum_delta_pp=float(delta.sum()),
            ci95_low_pp=float(lo),ci95_high_pp=float(hi),win_days=int((delta>1e-10).sum()),lose_days=int((delta < -1e-10).sum()),tie_days=int((delta.abs()<=1e-10).sum()),
            largest_gain_date=str(largest.date()),largest_gain_pp=float(delta.loc[largest]),mean_delta_excluding_largest_gain_pp=float(delta.drop(largest).mean()),
            inference='Exploratory date-block bootstrap; no correction for grid selection. Exclusion descriptive only.'))
    pd.DataFrame(comparisons).to_csv(OUT/'paired_comparison.csv', index=False)
    cfg.update(completed=True,completed_utc=stamp(),fits_completed=len(logs),feature_groups={'yesterday':YESTERDAY,'night':PUBLIC,'other':[c for c in cols if c not in YESTERDAY+PUBLIC]},
        data_audit=audit,selection_sha256=sha(OUT/'selection.json'),checks={'frozen_D_source_hashes':True,'48_day_D_predictions_reproduced':True,
        'first_day_all_five_independent_sklearn':True,'independent_metric_recalculation':True,'night_norm_monotonicity':True,'strict_train_cutoffs_and_50_stocks':True})
    save_json(OUT/'config.json',cfg)
    print(summary.to_string(index=False));print('FROZEN SELECTION',json.dumps(selection))

def evaluate_nov13():
    cfg = json.loads((OUT/'config.json').read_text()); selection = json.loads((OUT/'selection.json').read_text())
    assert cfg['completed'] and sha(OUT/'selection.json') == cfg['selection_sha256']
    assert sha(OUT/'summary.csv') == selection['summary_sha256']
    for path, expected in cfg['source_sha256'].items():assert sha(ROOT/path) == expected, path
    assert RHOS == cfg['rho_night_grid'] and LAMBDA == cfg['lambda_value'] and RHO_Y == cfg['rho_yesterday']
    out, private = OUT/'2026-11-13', PRIVATE/'2026-11-13'
    out.mkdir(exist_ok=True); private.mkdir(exist_ok=True)
    target = pd.Timestamp('2026-11-13')
    source = ROOT/'data/live/E7.2/2026-11-13/TX_20261113.csv'
    assert sha(source) == json.loads((source.parent/'download_metadata.json').read_text())['sha256']
    today = parse(source.read_bytes()); assert pd.to_datetime(today['交易日期']).eq(target).all()
    historic = pd.read_csv(SOURCE,dtype=str); assert pd.to_datetime(historic['交易日期']).max() < target
    night = public_features(pd.concat([historic,today[today['交易時段'].eq('盤後')]],ignore_index=True))
    raw, g, ids = inputs()
    with threadpool_limits(limits=4):
        tr, te, basecols = forecast_frame(raw,g,ids,target)
        tr2, te2, _ = forecast_frame(raw,g,ids,target,placeholder=2.)
        pd.testing.assert_frame_equal(tr[basecols+['y','realized_return']],tr2[basecols+['y','realized_return']])
        pd.testing.assert_frame_equal(te[basecols],te2[basecols])
        joined, alignment = add_public(pd.concat([tr,te],ignore_index=True),night)
        train = joined[joined.date < target]
        test = joined[joined.date.eq(target)].set_index('stock_id').loc[ids].reset_index()
        assert test.tx_night_missing.eq(0).all()
        grid = fit_grid(train,test,basecols+PUBLIC,independent=True)
    p = pd.concat([x for x,_ in grid],ignore_index=True)
    prior = pd.read_csv(ROOT/'data/live/E7.2/2026-11-13/unscored_predictions.csv',dtype={'id':str})
    old = prior[prior.strategy.eq('D_public_night')].set_index('id').loc[ids]
    control = p[p.strategy.eq(name(1))].set_index('stock_id').loc[ids]
    np.testing.assert_allclose(control.score.to_numpy(),old.score.to_numpy(),rtol=1e-9,atol=1e-10)
    assert np.array_equal(control.pred,old.prediction)
    p.to_csv(private/'unscored_predictions.csv',index=False)
    for strategy, x in p.groupby('strategy'):
        pd.DataFrame({'id':x.stock_id,'2026-11-13':x.pred}).to_csv(private/f'prediction_{strategy}.csv',index=False)
    prediction_hash = sha(private/'unscored_predictions.csv')
    save_json(out/'prediction_manifest.json',dict(saved_at_utc=stamp(),selection_sha256=sha(OUT/'selection.json'),prediction_sha256=prediction_hash,
        selected_strategy=selection['strategy'],train_max_date=str(train.date.max().date()),train_rows=len(train),
        note='All five forecasts frozen before this process loads Nov13 stock outcomes. Date was already opened previously; not an unseen evaluation.'))
    actual = []
    with zipfile.ZipFile(ROOT/'data/1113.zip') as z:
        for sid in ids:
            x = pd.read_csv(io.BytesIO(z.read(f'data/market/{sid}.csv')))
            x = x[x.date.eq('2026-11-13')]; assert len(x)==1
            r = x.iloc[0]; o,c = float(r['etl:adj_open']),float(r['etl:adj_close'])
            assert np.isfinite([o,c]).all() and min(o,c)>0 and int(c>o)==r.y
            actual.append(dict(stock_id=sid,date=target,y=int(c>o),realized_return=c/o-1))
    scored = p.merge(pd.DataFrame(actual),on=['date','stock_id'],validate='many_to_one')
    scored['correct'] = scored.pred.eq(scored.y)
    scored['signed_contribution_pct'] = 100*(2*scored.pred-1)*scored.realized_return
    scored.to_csv(private/'scored_predictions.csv',index=False)
    daily, summary, _ = verify_scores(scored)
    summary['selected_on_dev'] = summary.strategy.eq(selection['strategy'])
    summary['rho_night'] = summary.strategy.map({name(r):r for r in RHOS})
    for strategy,x in scored.groupby('strategy'):
        mask=summary.strategy.eq(strategy)
        for label, cond in {'TP':x.pred.eq(1)&x.y.eq(1),'FP':x.pred.eq(1)&x.y.eq(0),'FN':x.pred.eq(0)&x.y.eq(1),'TN':x.pred.eq(0)&x.y.eq(0)}.items():summary.loc[mask,label]=int(cond.sum())
    summary.to_csv(out/'summary.csv',index=False)
    chosen = scored[scored.strategy.eq(selection['strategy'])].merge(control[['pred']].rename(columns={'pred':'baseline_pred'}),left_on='stock_id',right_index=True,validate='one_to_one')
    changes = chosen[chosen.pred.ne(chosen.baseline_pred)].copy()
    changes['delta_contribution_pp'] = 200*(changes.pred-changes.baseline_pred)*changes.realized_return/50
    changes.to_csv(private/'selected_changes_vs_D.csv',index=False)
    history = pd.read_csv(PRIVATE/'stockday_predictions.csv',dtype={'stock_id':str},parse_dates=['date'])
    _, cumulative, _ = verify_scores(pd.concat([history,scored],ignore_index=True))
    cumulative.to_csv(out/'cumulative_summary.csv',index=False)
    pd.DataFrame([d for _,d in grid]).to_csv(out/'group_diagnostics.csv',index=False)
    alignment.to_csv(private/'public_alignment.csv',index=False)
    # Baselines are explicitly reused from the prior opened-date evaluation.
    baselines = pd.read_csv(ROOT/'results/E7.2/2026-11-13/summary.csv')
    baselines.to_csv(out/'prior_baselines.csv',index=False)
    save_json(out/'audit.json',dict(experiment='E7.4',date='2026-11-13',selected_strategy=selection['strategy'],selection_sha256=sha(OUT/'selection.json'),
        prediction_sha256=prediction_hash,source_sha256={str(x.relative_to(ROOT)):sha(x) for x in [source,ROOT/'data/1113.zip',Path(__file__)]},
        actual_up=int(sum(x['y'] for x in actual)),changed_vs_D=len(changes),helpful_changes=int(changes.correct.sum()),harmful_changes=int((~changes.correct).sum()),
        checks={'all_five_independent_sklearn':True,'synthetic_target_values_invariance':True,'original_D_reproduced':True,'target_day_session_excluded':True,'independent_metric_recalculation':True,'selection_frozen_before_evaluation':True},
        limitation='Nov13 already opened before this grid was proposed. Retrospective comparison, not pristine testing. No reselection after Nov13.'))
    print(summary.to_string(index=False));print('SELECTED CHANGES',changes[['stock_id','baseline_pred','pred','y','realized_return','delta_contribution_pp']].to_string(index=False))

if __name__ == '__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--stage',choices=['dev','nov13'],required=True);args=ap.parse_args()
    OUT.mkdir(parents=True,exist_ok=True);PRIVATE.mkdir(parents=True,exist_ok=True)
    develop() if args.stage=='dev' else evaluate_nov13()
