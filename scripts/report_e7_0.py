"""Verify and summarize the fixed E7.0 run; no training or strategy selection."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/E7.0'

def main():
    config=json.loads((OUT/'config.json').read_text());assert config['completed']
    p=pd.read_csv(ROOT/'data/live/E7.0/stockday_predictions.csv',dtype={'stock_id':str})
    f=pd.read_csv(ROOT/'data/live/E7.0/fit_log.csv');daily=pd.read_csv(ROOT/'data/live/E7.0/daily_metrics.csv')
    s=pd.read_csv(OUT/'summary.csv');m=pd.read_csv(OUT/'monthly_summary.csv');boots=pd.read_csv(OUT/'paired_bootstrap_exploratory.csv')
    actual=p.groupby(['date','stock_id'])[['y','realized_return','prev_direction']].nunique(dropna=False)
    assert actual.eq(1).all().all()
    assert (f.train_max_date<f.date).all()
    for name,g in f.groupby('strategy'):
        assert g.sort_values('date').train_rows.diff().dropna().eq(50).all()
    for name,g in p.groupby('strategy'):
        pnl=(2*g.pred-1)*g.realized_return
        r=s[s.strategy.eq(name)].iloc[0]
        assert np.isclose(100*pnl.mean(),r.mean_AR_pct)
        assert int(g.pred.eq(g.y).sum())==r.correct_stockdays
    pivot=daily.pivot(index='date',columns='strategy',values='ar')
    assert np.allclose(pivot.Yesterday,-pivot.ReverseYesterday)
    assert np.allclose(pivot.AlwaysUp,-pivot.AlwaysDown)
    checks=dict(actuals_identical_across_strategies=True,strict_training_cutoff=True,
        train_growth_50_per_date=True,independent_AR_and_accuracy=True,opposite_baseline_identities=True,
        model_fits=len(f),validation_dates=len(pivot),strategy_stockday_rows=len(p))
    (OUT/'verification.json').write_text(json.dumps(checks,indent=2)+'\n')
    yesterday=s.set_index('strategy').loc['Yesterday']
    new=s[s.strategy.str.startswith(('Flip','Transition'))].sort_values('mean_AR_pct',ascending=False)
    best=new.iloc[0];name=best.strategy
    lines=['# E7.0 — 昨日方向＋逐日保留／翻轉修正','',
        '本實驗依使用者要求，以「每股沿用前一個有效交易日的盤中方向」為起點，再比較規則或模型修正。',
        f'評估 {config["start"]}～{config["end"]}，{len(pivot)} 個有效日期、每策略 {len(pivot)*50:,} 股票日。這段資料先前已開封，E7 是新的開發實驗；不能視為獨立測試或已提交實盤績效。','',
        f'新修正策略中平均 AR 最高為 **{name}：{best.mean_AR_pct:+.6f}%**；Yesterday 為 **{yesterday.mean_AR_pct:+.6f}%**，差額 **{best.mean_AR_pct-yesterday.mean_AR_pct:+.6f} 個百分點**。這是此開發期間內的排名，不是未來勝率保證。','',
        '## 設計與限制','',
        '- 初始訓練為 2026/08/31 以前；每日只用日期小於 t 的資料擬合，再預測 t，下一天才加入 t 的標籤。',
        '- 昨日方向指 adjusted close > adjusted open，而非昨收相對前收；昨日平盤記 0。刪除 10/23 的 50 筆無效價格，再建立 lag；缺昨日資料的最初訓練列不使用。',
        '- 保留目標 keep = 1[今日二元方向等於昨日方向]；昨日方向 s∈{-1,+1}，沿用昨日的實現報酬 q=s*r。預期 q<0 時，翻轉比沿用更好。',
        '- 所有新規則和模型都不使用當日美股或其他當日外部欄位。核心 14 欄 = E6 去美股 12 欄＋昨日方向＋前兩日方向；情境 28 欄再加原 E6 的 14 個市場／產業／落後特徵。',
        '- 時間權重 (1+日曆距離/90)^(-2)，每次訓練正規化平均為 1。所有補值只用當次訓練中位數。產業使用既有固定分組，並非歷史成分時點資料。',
        '- stock／sector／breadth transition：依「昨日方向」與個股／產業／昨日市場上漲比例三分組，估計加權 q。以全市場同昨日方向的 q 作平滑，強度分別 20／100／100 個平均權重股票日。q>=0 保留，否則翻轉。',
        '- FlipBCE14／28：以 abs(r) 截斷於訓練 P99 × 時間權重訓練 keep 分類，P(keep)>=0.5 保留；conservative 門檻固定 0.4，只有更強反轉訊號才翻。此加權分數不是一般未加權保留機率。',
        '- FlipHuber28：直接以 100*q 為迴歸目標；預測 q>=0 保留，否則翻轉。',
        '- 三種模型每日重訓，樹參數沿用 E6：120 棵、深度 3、7 葉、葉最少 250、lr .04、L2 100、欄抽樣 .8、seed42、CPU。BCE28 的兩種門檻共用同一模型。',
        '- 3×48=144 次模型擬合；另有規則、基準及原 E6 三個候選。E6 候選直接重用原逐日預測檔，沒有重選參數。E6 美股公布時間、修訂快照等限制仍存在。',
        '- 「先猜昨日，再由模型翻轉」本身沒有增加新資訊；若允許大量翻轉，它也可能只是一般方向模型的另一種表示。要檢查翻轉比例與翻轉帶來的增益，而非只看名稱。','',
        '## 全期間結果','',
        'AR 是每日 50 股等權 signed return 的平均；每日 AR 總和不是複利。翻轉比例是相對昨日方向的不同預測比例；翻轉增益以全部股票日為分母。','',
        '| 策略 | 平均 AR % | 日 AR 總和 % | 準確率 % | 正 AR 日期 | 翻轉比例 % | 相對昨日增益 pp |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for r in s.itertuples():lines.append(f'| {r.strategy} | {r.mean_AR_pct:+.6f} | {r.sum_daily_AR_pct:+.6f} | {r.accuracy_pct:.4f} | {r.positive_AR_days}/{r.days} | {r.flip_pct:.2f} | {r.flip_gain_mean_pp:+.6f} |')
    selected=[name,'Yesterday','ReverseYesterday','R14_mixed','BCE28_return_cap99','H14_uniform_control','FlipBCE28_conservative']
    selected=list(dict.fromkeys(selected))
    lines+=['','## 分月平均 AR %','','| 策略 | 9 月 | 10 月 | 11 月（截至 12 日） |','|---|---:|---:|---:|']
    mp=m.pivot(index='strategy',columns='month',values='mean_AR_pct')
    for n in selected:lines.append('| '+n+' | '+' | '.join(f'{mp.loc[n,c]:+.6f}' for c in mp.columns)+' |')
    lines+=['','## 最近日與翻轉診斷','','| 日期 | 策略 | AR % | 正確股數 / 50 | 翻轉股數 / 50 |','|---|---|---:|---:|---:|']
    for date in sorted(p.date.unique())[-2:]:
        for n in selected:
            x=p[p.date.eq(date)&p.strategy.eq(n)];d=daily[daily.date.eq(date)&daily.strategy.eq(n)].iloc[0]
            lines.append(f'| {date} | {n} | {100*d.ar:+.6f} | {int(d.correct)} | {int(x.pred.ne(x.prev_direction).sum())} |')
    lines+=['','## 不確定性','','按日期配對、長度 5 的循環區塊 bootstrap，3,000 次；保留同日股票相關性，但沒有對策略搜尋作多重比較校正。以下為新修正策略開發第一名的差額區間，不是選模後可直接宣稱的顯著性。','',
            '| 策略 | 比較對象 | 平均差額 pp | 探索性 95% 區間 pp |','|---|---|---:|---|']
    for r in boots[boots.strategy.eq(name)].itertuples():lines.append(f'| {name} | {r.baseline} | {r.mean_delta_pp:+.6f} | [{r.ci95_low_pp:+.6f}, {r.ci95_high_pp:+.6f}] |')
    lines+=['','## 重現與驗證','',
        '```sh','.venv/bin/python experiments/e7_0_yesterday_correction.py','.venv/bin/python scripts/report_e7_0.py','```','',
        '需要原始 ZIP 與原 E6 私有逐日預測檔（來源 SHA-256 已記錄於 config）；原始資料與個股／逐日結果保持在 gitignored data/live。tracked results/E7.0 只有跨日彙總、分月、設定、區間及驗證紀錄。',
        '通過：特徵前綴不變性、修改當日結果不影響當日特徵、訓練日期嚴格小於目標日、每次新增 50 訓練列、策略間真實值一致、各日每股唯一預測、獨立 AR／正確率重算，以及翻轉增益恆等式。未產生未來交易日提交。','']
    (ROOT/'docs/E7_0_YESTERDAY_CORRECTION.md').write_text('\n'.join(lines))
    print(checks)
    print('Best new strategy:',name)

if __name__=='__main__':main()
