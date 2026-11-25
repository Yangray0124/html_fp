"""Generate the Nov 25 pre-open E7.7 forecasts from the captured inputs."""
from pathlib import Path
import json

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from replay_nov23_C_D import ROOT, P as NOV23, frames, teacher, prior_public
from e6_0_daily_online import read_inputs, sha
from e7_2_public_futures import PUBLIC, predict
from collect_taifex_tx import parse


TARGET = pd.Timestamp('2026-11-25')
LAST = pd.Timestamp('2026-11-24')
OUT = ROOT / 'data/live/E7.7_forecast_2026-11-25'


def preopen():
    now = pd.Timestamp.now(tz='Asia/Taipei')
    assert now.date() == TARGET.date() and 5 <= now.hour < 9, now
    return now.isoformat()


def write_once(path, content):
    if path.exists():
        assert path.read_bytes() == content, f'Conflicting saved file: {path}'
    else:
        with path.open('xb') as output:
            output.write(content)


def main():
    preopen()
    archive = OUT / 'teacher_1125.zip'
    write_once(archive, (ROOT / 'data/1125.zip').read_bytes())
    raw, global_history, ids, _, _ = teacher()
    base = ROOT / 'data/fin_pred_data.zip'
    old, old_global, old_ids = read_inputs(base, NOV23 / 'teacher_1123.zip', pd.Timestamp('2026-11-23'))
    new, new_global, new_ids = read_inputs(base, archive, TARGET)
    assert ids == old_ids == new_ids
    past = old[old.date > raw.date.max()]
    recent = new[new.date == LAST]
    assert past.groupby('date').size().tolist() == [50]*4 and recent.stock_id.nunique() == 50
    previous = past.reset_index(drop=True)
    completed = new[new.date.isin(past.date)].reset_index(drop=True)
    changed = ~(previous.eq(completed) | (previous.isna() & completed.isna()))
    changed_rows = changed.any(axis=1)
    assert previous.loc[changed_rows,'date'].eq(pd.Timestamp('2026-11-23')).all()
    pd.testing.assert_frame_equal(previous[['date','stock_id','etl:adj_open','etl:adj_close','y']],
                                  completed[['date','stock_id','etl:adj_open','etl:adj_close','y']])
    backfilled = changed.sum()[lambda counts: counts > 0].astype(int).to_dict()
    past = completed
    raw = pd.concat([raw, past, recent], ignore_index=True)
    assert raw.date.max() == LAST
    today = new[new.date == TARGET]
    assert today.stock_id.nunique() == len(today) == 50 and today[['etl:adj_open','etl:adj_close','y']].eq(-1).all().all()

    # Keep frozen history, then complete Nov23 global placeholders from the pre-open archive.
    cutoff = pd.Timestamp('2026-11-23')
    old_rows = old_global[(old_global.date > global_history.date.max()) & (old_global.date < cutoff)]
    latest = new_global[new_global.date >= cutoff].copy()
    for key, field in [('nasdaq','^IXIC'), ('sp500','^GSPC')]:
        us = json.loads((OUT / f'{key}.json').read_text())['chart']['result'][0]
        dates = pd.to_datetime(us['timestamp'], unit='s', utc=True).tz_convert('America/New_York')
        closes = pd.Series(us['indicators']['quote'][0]['close'], index=dates.date)
        np.testing.assert_allclose(latest.loc[latest.date.eq(TARGET),field], closes.loc[LAST.date()], atol=.01, rtol=1e-8)
    latest.loc[latest.date.eq(TARGET), latest.columns.difference(['date','^IXIC','^GSPC'])] = np.nan
    globals_ = pd.concat([global_history, old_rows, latest], ignore_index=True)

    history, _ = prior_public()
    manifest = json.loads((ROOT / 'data/live/E7.2_forecast_2026-11-18/metadata.json').read_text())
    parts = [history]
    for name, digest in manifest['source_sha256'].items():
        if '/E7.2_forecast_2026-11-18/TX_' in name:
            assert sha(ROOT / name) == digest
            data = parse((ROOT / name).read_bytes())
            parts.append(data[data['交易時段'].eq('一般' if 'TX_20261117_' in name else '盤後')])
    prior = parse((NOV23 / 'TX_20261118_20261123.csv').read_bytes())
    dates = pd.to_datetime(prior['交易日期'])
    parts.append(prior[(dates > '2026-11-18') | prior['交易時段'].eq('一般')])
    tx = parse((OUT / 'TX.csv').read_bytes())
    dates = pd.to_datetime(tx['交易日期'])
    assert set(dates) == {LAST, TARGET} and tx['契約'].eq('TX').all()
    parts.append(tx[dates.lt(TARGET) | tx['交易時段'].eq('盤後')])
    tr, te, base_cols, mapping = frames(raw, globals_, ids, pd.concat(parts, ignore_index=True), TARGET)
    assert len(base_cols) == 63 and tr.date.max() == LAST and te.tx_night_missing.eq(0).all()
    assert te.stock_id.tolist() == ids and te.last_stock_source_date.eq(LAST).all()
    night = mapping[mapping.date.eq(TARGET)].iloc[0]
    assert night.day_source_date == LAST and night.night_source_date == TARGET

    info = dict(date=str(TARGET.date()),train_end=str(LAST.date()),train_rows=len(tr),night_return_pct=100*night.tx_night_return,
                teacher_sha256=sha(archive), historical_Nov23_updates=backfilled,forecast={})
    details = pd.DataFrame({'id':ids})
    for mode, cols in [('D',base_cols + PUBLIC), ('C',base_cols)]:
        score, _, _ = predict(tr, te, cols)
        assert np.isfinite(score).all()
        pred = (score > 0).astype(int)
        out = OUT / f'prediction_2026-11-25_E7.7_{mode}.csv'
        frame = pd.DataFrame({'id':ids,'2026-11-25':pred})
        timestamp = preopen()
        write_once(out,frame.to_csv(index=False).encode())
        pd.testing.assert_frame_equal(pd.read_csv(out,dtype={'id':str}),frame)
        info['forecast'][mode] = dict(up=int(pred.sum()),down=int(50-pred.sum()),generated_taipei=timestamp,sha256=sha(out))
        details[mode] = pred
        details[mode+'_return_pct'] = score*100
    write_once(OUT/'details.csv',details.to_csv(index=False).encode())
    info['different'] = int(details.D.ne(details.C).sum())
    if not (OUT/'metadata.json').exists():
        (OUT/'metadata.json').write_text(json.dumps(info,indent=2)+'\n')
    print(json.dumps(info,indent=2))


if __name__ == '__main__':
    with threadpool_limits(limits=4):
        main()
