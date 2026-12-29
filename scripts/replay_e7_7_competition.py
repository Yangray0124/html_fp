"""Offline E7.7 C/D replay. Per-stock data and forecasts stay under data/live."""
from __future__ import annotations

import argparse
import io
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from replay_nov23_C_D import ROOT, frames, read_inputs, predict, PUBLIC, sha

DAYS = pd.bdate_range("2026-11-16", "2026-12-24")
US = ["^IXIC", "^GSPC"]
SOURCE = "ntu_ml_report/sources/FinMind_TX_20261113_20261224.json"
OUT = ROOT / "data/live/E7.7_replay"


def load_tx(history: Path, bundle: ZipFile) -> pd.DataFrame:
    old = pd.read_csv(history, dtype=str)
    old["交易日期"] = pd.to_datetime(old["交易日期"])
    recent = pd.DataFrame(json.loads(bundle.read(SOURCE))["data"])
    recent = recent[recent.futures_id.eq("TX")].rename(columns={
        "date": "交易日期", "contract_date": "到期月份(週別)", "open": "開盤價",
        "max": "最高價", "min": "最低價", "close": "收盤價", "volume": "成交量",
    })
    recent["交易時段"] = recent.trading_session.map({"position": "一般", "after_market": "盤後"})
    recent["交易日期"] = pd.to_datetime(recent["交易日期"])
    if recent["交易時段"].isna().any() or old["交易日期"].max() != pd.Timestamp("2026-11-12"):
        raise ValueError("Unexpected TX session or historical cutoff")
    return pd.concat([old, recent], join="inner", ignore_index=True)


def check_capture(folder: Path, date: str, mode: str, ids: list[str], score: np.ndarray) -> bool:
    directory = folder / "live" / f"E7.7_forecast_{date}"
    files = list(directory.glob(f"prediction_{date}_E7.7_{mode}*.csv"))
    if not files:
        return False
    path, = files
    saved = pd.read_csv(path, dtype={"id": str})
    if saved.id.tolist() != ids:
        raise ValueError(f"Stock order mismatch: {path}")
    np.testing.assert_array_equal(saved[date], (score > 0).astype(int), err_msg=str(path))
    if date == "2026-11-18":
        name = "C_prediction_details.csv" if mode == "C" else "prediction_details.csv"
        field = "predicted_intraday_return_pct"
    else:
        name = "details.csv"
        field = mode + ("_return_pct" if date == "2026-11-25" else "_pct")
    details = pd.read_csv(directory / name, dtype={"id": str}).set_index("id").loc[ids]
    np.testing.assert_allclose(score * 100, details[field], atol=1e-8, rtol=0, err_msg=str(path))
    return True


def session_frames(t: pd.Timestamp, raw: pd.DataFrame, global_data: pd.DataFrame,
             ids: list[str], tx: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, list[str], dict]:
    # Limit inputs before calling the same feature builder used for live predictions.
    history = raw.loc[raw.date < t]
    g = global_data.loc[global_data.date <= t].copy()
    g.loc[g.date == t, g.columns.difference(["date", *US])] = np.nan
    before_open = tx[(tx["交易日期"] < t) | ((tx["交易日期"] == t) & tx["交易時段"].eq("盤後"))]
    tr, te, base, mapping = frames(history, g, ids, before_open, t)
    night = mapping.loc[mapping.date == t].iloc[0]
    if not (len(base) == 63 and len(PUBLIC) == 7 and tr.date.max() < t
            and te.stock_id.tolist() == ids and te.tx_night_missing.eq(0).all()
            and night.night_source_date == t and night.day_source_date < t):
        raise ValueError(f"Incomplete or misaligned features on {t}")
    meta = dict(date=str(t.date()), train_end=str(tr.date.max().date()), train_rows=len(tr),
                contract=night.contract, night_pct=100 * night.tx_night_return)
    return tr, te, base, meta


def forecast(t: pd.Timestamp, raw: pd.DataFrame, global_data: pd.DataFrame,
             ids: list[str], tx: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    tr, te, base, meta = session_frames(t, raw, global_data, ids, tx)
    result = pd.DataFrame({"date": meta["date"], "id": ids})
    for mode, cols in [("C", base), ("D", base + PUBLIC)]:
        score = predict(tr, te, cols)[0]
        if not np.isfinite(score).all():
            raise ValueError(f"Invalid {mode} prediction on {t}")
        result[mode + "_pct"] = 100 * score
        result[mode] = (score > 0).astype(int)
    return result, meta


def load_inputs(data: Path, bundle_path: Path) -> tuple[
    pd.DataFrame, pd.DataFrame, list[str], pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, str]
]:
    base = data / "fin_pred_data.zip"
    frozen = data / "1112.zip"
    history = data / "live/E7.2/taifex/TX_all.csv"
    with ZipFile(bundle_path) as bundle:
        raw, g, ids = read_inputs(base, io.BytesIO(bundle.read("data.zip")), DAYS[-1])
        tx = load_tx(history, bundle)
        ref = pd.read_csv(io.BytesIO(bundle.read("ntu_ml_report/phase2_daily.csv"))).set_index("date")
        nights = pd.read_csv(io.BytesIO(bundle.read("ntu_ml_report/tx_night_reconstructed.csv")))
        nights = nights.set_index("competition_date")
    # Original forecast_nov18.teacher() appended to the Nov 12 snapshot.
    # Later releases backfilled four exchange holidays in the global series.
    cutoff = pd.Timestamp("2026-11-12")
    old, old_g, old_ids = read_inputs(base, frozen, cutoff)
    if ids != old_ids or old.date.max() != cutoff or old_g.date.max() != cutoff:
        raise ValueError("Incompatible Nov 12 snapshot")
    raw = pd.concat([old, raw.loc[raw.date > cutoff]], ignore_index=True)
    g = pd.concat([old_g, g.loc[g.date > cutoff]], ignore_index=True)
    if list(ref.index) != DAYS.strftime("%Y-%m-%d").tolist() or len(ids) != 50:
        raise ValueError("Unexpected competition schedule or universe")
    hashes = {p.name: sha(p) for p in (base, frozen, history, bundle_path)}
    return raw, g, ids, tx, ref, nights, hashes


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data", help="Historical project data folder")
    parser.add_argument("--bundle", type=Path, default=ROOT.parent / "html_fp_local_20261227.zip")
    args = parser.parse_args()
    raw, g, ids, tx, ref, nights, hashes = load_inputs(args.data, args.bundle)
    daily, records = [], []
    with threadpool_limits(limits=2):
        for t in DAYS:
            frame, row = forecast(t, raw, g, ids, tx)
            date = row["date"]
            if row["train_end"] != ref.loc[date, "previous_session"]:
                raise ValueError(f"Unexpected training cutoff on {date}")
            np.testing.assert_allclose(row["night_pct"], nights.loc[date, "night_open_to_close_pct"],
                                       atol=5.1e-7, rtol=0)
            # Reveal outcomes only after both forecasts for this day are fixed.
            actual = raw.loc[raw.date == t].set_index("stock_id").loc[ids]
            ret = 100 * (actual["etl:adj_close"] / actual["etl:adj_open"] - 1).to_numpy()
            np.testing.assert_array_equal(actual.y, (ret > 0).astype(int))
            frame["actual_pct"] = ret
            row["down_ar_pct"] = -ret.mean()
            np.testing.assert_allclose(row["down_ar_pct"], ref.loc[date, "e00_ar_pct"], atol=1e-9, rtol=0)
            for mode in ("C", "D"):
                flags = frame[mode].to_numpy()
                row[mode + "_matched"] = check_capture(args.data, date, mode, ids,
                                                       frame[mode + "_pct"].to_numpy() / 100)
                row[mode + "_up"] = int(flags.sum())
                row[mode + "_correct"] = int((flags == (ret > 0)).sum())
                row[mode + "_ar_pct"] = float(((2 * flags - 1) * ret).mean())
            row["D_minus_C_pp"] = row["D_ar_pct"] - row["C_ar_pct"]
            daily.append(row)
            records.append(frame)
            print(date, row["D_up"], row["D_correct"], f'{row["D_ar_pct"]:+.5f}%', flush=True)

    OUT.mkdir(exist_ok=True, parents=True)
    summary = pd.DataFrame(daily)
    summary["D_cumulative_pct"] = summary.D_ar_pct.cumsum()
    summary.to_csv(OUT / "daily.csv", index=False, float_format="%.10f")
    pd.concat(records).to_csv(OUT / "stockdays.csv", index=False, float_format="%.12f")
    (OUT / "inputs.json").write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8")
    print(summary[["C_ar_pct", "D_ar_pct", "down_ar_pct"]].agg(["mean", "sum"]))
    print("Matched archived D dates:", summary.loc[summary.D_matched, "date"].tolist())


if __name__ == "__main__":
    main()
