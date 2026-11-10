"""50-stock vs US/global index correlations using the supplied course ZIP.

Usage:
  python scripts/analyze_top50_global_indices.py --zip fin_pred_data.zip

Interpretation:
* Course Global ^IXIC/^GSPC columns carry a US closing value aligned to the
  NEXT Taiwan trading calendar date (verified for 2020-01-03/06 against
  historical US market closes). They are not same-US-date closes.
* Global index percentage returns use adjacent available Global CSV rows;
  these are not necessarily consecutive US sessions across holidays.
* Stock close-close, overnight, and intraday returns are different targets.
* Only descriptive Pearson r is calculated; not causal or a live strategy.
* ^TWII and ^KS11 same-TW-date close are descriptive post-open variables
  and cannot be used for a 09:00 Taipei contest forecast.
* Earlier E1.x/E2.x models ALSO .shift(1) after joining Global to stocks;
  these results remain historical but may use an extra trading-day lag.
"""
from __future__ import annotations
import argparse
import io
import json
import zipfile
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

GLOBAL_COLS={"nasdaq":"^IXIC","sp500":"^GSPC",
             "vix":"^VIX","kospi":"^KS11","taiex":"^TWII"}
RETURN_TYPES={"cc":"stock_cc","overnight":"stock_overnight",
              "intraday":"stock_intraday"}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--zip",type=Path,default=Path("fin_pred_data.zip"))
    p.add_argument("--outdir",type=Path,default=Path("results/Top50"))
    p.add_argument("--names",type=Path,default=Path(
        "results/Top50/top50_taiex_daily_correlation_2020_2025.csv"))
    a=p.parse_args();a.outdir.mkdir(parents=True,exist_ok=True)
    names=pd.read_csv(a.names,dtype={"code":str}).set_index("code")
    with zipfile.ZipFile(a.zip) as z:
        codes=[str(c) for c in json.loads(z.read("data/info.json"))["Top50@Y"]]
        g=pd.read_csv(io.BytesIO(z.read("data/global/global_data.csv")),
                      parse_dates=["date"]).sort_values("date")
        g=g[g.date<"2026-01-01"].copy()
        for alias,col in GLOBAL_COLS.items():
            g[alias+"_ret"]=g[col].pct_change(fill_method=None)
        g["vix_delta"]=g["^VIX"].diff()
        for alias in ("nasdaq","sp500"):
            g[alias+"_ret_shift1"]=g[alias+"_ret"].shift(1)
        rows=[]
        for rank,code in enumerate(codes,1):
            d=pd.read_csv(io.BytesIO(z.read(f"data/market/{code}.csv")),
                          parse_dates=["date"]).sort_values("date")
            d=d[d.date<"2026-01-01"].copy()
            d["stock_cc"]=d["etl:adj_close"].pct_change(fill_method=None)
            d["stock_overnight"]=d["etl:adj_open"]/d["etl:adj_close"].shift(1)-1
            d["stock_intraday"]=d["etl:adj_close"]/d["etl:adj_open"]-1
            d=d.merge(g[["date"]+[x for x in g.columns if
                       x.endswith("_ret") or x.endswith("_ret_shift1") or
                       x=="vix_delta"]],on="date",how="left")
            rec={"rank":rank,"code":code,"company":names.loc[code,"company"],
                 "industry":names.loc[code,"industry_group"],
                 "market":names.loc[code,"market"]}
            for key in ("nasdaq","sp500","vix","kospi","taiex"):
                source="vix_delta" if key=="vix" else key+"_ret"
                for output,col in RETURN_TYPES.items():
                    xy=d[[source,col]].replace([np.inf,-np.inf],np.nan).dropna()
                    rec[f"r_{key}_{output}"]=xy[source].corr(xy[col])
                    rec[f"n_{key}_{output}"]=len(xy)
            for key in ("nasdaq","sp500"):
                source=key+"_ret_shift1"
                for output,col in (("cc","stock_cc"),("intraday","stock_intraday")):
                    xy=d[[source,col]].replace([np.inf,-np.inf],np.nan).dropna()
                    rec[f"r_{key}_extra_shift1_{output}"]=xy[source].corr(xy[col])
            rows.append(rec)
    df=pd.DataFrame(rows)
    df.to_csv(a.outdir/"top50_us_global_correlations_2020_2025.csv",
              index=False,encoding="utf-8-sig")
    keys=["r_nasdaq_cc","r_sp500_cc","r_nasdaq_overnight",
          "r_sp500_overnight","r_nasdaq_intraday","r_sp500_intraday",
          "r_vix_intraday","r_kospi_cc","r_taiex_cc"]
    df[keys].agg(["mean","median","min","max"]).T.to_csv(
        a.outdir/"top50_us_global_summary.csv")
    cols=["r_nasdaq_cc","r_sp500_cc","r_nasdaq_intraday",
          "r_sp500_intraday","r_vix_intraday","r_taiex_cc"]
    labels=["NASDAQ / TW close-close","S&P 500 / TW close-close",
            "NASDAQ / TW intraday","S&P 500 / TW intraday",
            "VIX change / TW intraday","TAIEX / TW close-close"]
    arranged=df.sort_values("r_nasdaq_cc",ascending=False).reset_index(drop=True)
    fig,ax=plt.subplots(figsize=(11,17))
    m=ax.imshow(arranged[cols].to_numpy(),cmap="RdBu_r",vmin=-.7,vmax=.7,
                aspect="auto")
    ax.set_yticks(range(len(arranged)),
                  [f"{r.code} {r.company}" for r in arranged.itertuples()])
    ax.set_xticks(range(len(cols)),labels,rotation=20,ha="right")
    for i in range(len(arranged)):
        for j,col in enumerate(cols):
            v=float(arranged.iloc[i][col])
            ax.text(j,i,f"{v:+.2f}",ha="center",va="center",fontsize=7)
    fig.colorbar(m,ax=ax,orientation="horizontal",pad=.07,label="Pearson r")
    ax.set_title("Course 50 stocks vs global indices, 2020–2025")
    fig.tight_layout()
    fig.savefig(a.outdir/"top50_us_global_heatmap.svg")
    fig.savefig(a.outdir/"top50_us_global_heatmap.png",dpi=160)
    plt.close(fig)
    print(df[["code","company"]+keys].round(3).to_string(index=False))
    print("Summary:")
    print(df[keys].agg(["mean","median","min","max"]).T.round(3).to_string())

if __name__=="__main__":
    main()
