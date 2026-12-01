"""Summarize Phase 2 TX nights from the project's timestamped TAIFEX downloads."""
import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd
from collect_taifex_tx import parse

ROOT = Path(__file__).resolve().parents[1]
LIVE = ROOT / "data/live"
DEST = ROOT / "results/competition/tx_night.csv"
TZ = "Asia/Taipei"
PRICE = ["開盤價", "最高價", "最低價", "收盤價", "成交量"]


def sources():
    folders = [*LIVE.glob("E7.*_forecast_*"), *LIVE.glob("E7.*_replay_*"),
               LIVE / "E7.2/2026-11-13"]
    for folder in sorted(folders):
        for path in sorted(folder.glob("TX*.csv")):
            options = [path.with_suffix(".json"), path.with_suffix(".meta.json"),
                       Path(str(path) + ".meta.json"),
                       path.with_name(path.stem + "_metadata.json"),
                       folder / "download_metadata.json"]
            meta = json.loads(next(p for p in options if p.exists()).read_text())
            body = path.read_bytes()
            assert hashlib.sha256(body).hexdigest() == meta["sha256"], path
            timestamp = next(meta[k] for k in ("downloaded_at_utc", "downloaded_at_taipei",
                                               "time", "utc") if k in meta)
            df = parse(body)
            df["captured"] = pd.Timestamp(timestamp).tz_convert(TZ)
            df["source"] = str(path.relative_to(ROOT))
            df["sha256"] = meta["sha256"]
            yield df


def report(as_of):
    # Weekday blocks in the course handout, final_extracted.txt lines 230-232.
    dates = pd.bdate_range("2026-11-16", "2026-12-24")
    assert len(dates) == 29
    raw = pd.concat(sources(), ignore_index=True)
    raw = raw[raw["契約"].eq("TX") & raw["到期月份(週別)"].str.fullmatch(r"\d{6}")].copy()
    raw["date"] = pd.to_datetime(raw["交易日期"])
    raw[PRICE] = raw[PRICE].apply(pd.to_numeric, errors="coerce")
    raw = raw.sort_values("captured")
    rows = []
    for date in dates:
        row = {"date": date.date().isoformat()}
        rows.append(row)
        if date > as_of:
            row["status"] = "future"
            continue
        night = raw[(raw.date == date) & raw["交易時段"].eq("盤後") &
                    raw[PRICE].gt(0).all(axis=1)]
        if night.empty:
            row["status"] = "missing"
            continue
        near = night["到期月份(週別)"].min()
        snapshots = night[night["到期月份(週別)"].eq(near)]
        r = snapshots.iloc[0]
        assert snapshots[PRICE].drop_duplicates().shape[0] == 1, (date, near)
        previous = raw[(raw.date < date) & raw["交易時段"].eq("一般") &
                       raw["到期月份(週別)"].eq(near) & raw["收盤價"].gt(0)]
        prev = previous[previous.date.eq(previous.date.max())].iloc[0]
        op, high, low, close, volume = r[PRICE]
        assert low <= min(op, close) <= max(op, close) <= high
        deadline = date.tz_localize(TZ) + pd.Timedelta(hours=9)
        row.update(status="preopen" if r.captured < deadline else "retrospective",
                   contract=near, night_open=op, night_high=high, night_low=low,
                   night_close=close, night_volume=int(volume), night_change_points=close-op,
                   night_return_pct=100*(close/op-1), previous_day=prev.date.date().isoformat(),
                   previous_day_close=prev["收盤價"], vs_previous_day_close_pct=100*(close/prev["收盤價"]-1),
                   first_capture_taipei=r.captured.isoformat(), source=r.source, sha256=r.sha256)
    result = pd.DataFrame(rows)
    DEST.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(DEST,index=False,float_format="%.6f")
    print(result[["date","status","contract","night_return_pct"]].to_string(index=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--as-of", default=pd.Timestamp.now(tz=TZ).date().isoformat())
    report(pd.Timestamp(parser.parse_args().as_of))
