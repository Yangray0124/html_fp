"""Validate E6.0 saved outputs and create aggregate-only report/figure."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/E6.0'
PRIVATE=ROOT/'data/live/E6.0'

def table(frame,columns,formats=None):
    formats=formats or {}
    lines=['| '+' | '.join(columns.values())+' |','|'+'|'.join(['---']*len(columns))+'|']
    for _,r in frame.iterrows():
        cells=[]
        for key in columns:
            v=r[key]
            cells.append(formats[key].format(v) if key in formats else str(v))
        lines.append('| '+' | '.join(cells)+' |')
    return '\n'.join(lines)

def main():
    cfg=json.loads((OUT/'config.json').read_text());assert cfg['completed']
    p=pd.read_csv(PRIVATE/'stockday_predictions.csv',parse_dates=['date'],dtype={'stock_id':str})
    fit=pd.read_csv(PRIVATE/'fit_log.csv',parse_dates=['date','train_max_date'])
    s=pd.read_csv(OUT/'summary.csv');monthly=pd.read_csv(OUT/'monthly_summary.csv')
    d=pd.read_csv(PRIVATE/'daily_metrics.csv',parse_dates=['date'])
    b=pd.read_csv(OUT/'paired_bootstrap_exploratory.csv')
    strategies=[v['name'] for v in cfg['strategies']];days=cfg['validation_days']
    assert len(p)==(len(strategies)+3)*days*50
    assert not p.duplicated(['strategy','date','stock_id']).any()
    assert p.groupby(['strategy','date']).size().eq(50).all()
    assert p.pred.isin([0,1]).all() and p.y.isin([0,1]).all()
    assert np.isfinite(p[['score','realized_return']]).all().all()
    assert (p.y==(p.realized_return>0)).all()
    assert len(fit)==days*len(strategies) and (fit.train_max_date<fit.date).all()
    assert not fit.duplicated(['strategy','date']).any()
    for name,g in fit.groupby('strategy'):
        g=g.sort_values('date')
        assert np.array_equal(g.train_rows.to_numpy(),cfg['first_training_rows']+50*np.arange(days))
    for _,r in s.iterrows():
        group=p[p.strategy.eq(r.strategy)]
        pnl=(2*group.pred-1)*group.realized_return
        np.testing.assert_allclose(pnl.mean()*100,r.mean_AR_pct,rtol=1e-10,atol=1e-10)
        np.testing.assert_allclose(pnl.sum()/50*100,r.sum_daily_AR_pct,rtol=1e-10,atol=1e-10)
        assert int((group.pred==group.y).sum())==r.correct_stockdays
    np.testing.assert_allclose(s.set_index('strategy').loc['AlwaysUp','mean_AR_pct'],
        -s.set_index('strategy').loc['AlwaysDown','mean_AR_pct'])
    status=dict(stockday_rows=len(p),model_fits=len(fit),valid_dates=days,
        duplicate_prediction_keys=0,all_date_batches_50=True,strict_training_cutoff=True,
        training_grows_50_per_day=True,metric_recalculation='passed',baseline_sign_identity='passed',
        feature_causality_checks=cfg['integrity_checks'])
    (OUT/'verification.json').write_text(json.dumps(status,indent=2)+'\n')
    learned=s[s.strategy.isin(strategies)].sort_values('mean_AR_pct',ascending=False)
    winner=learned.iloc[0]
    # Aggregate-only figure: no per-date or per-stock series is published.
    fig,axs=plt.subplots(1,2,figsize=(13,8),sharey=True)
    chart=s.sort_values('mean_AR_pct')
    colors=['#94a3b8' if n in ['AlwaysUp','AlwaysDown','Yesterday'] else '#2563eb' for n in chart.strategy]
    axs[0].barh(chart.strategy,chart.sum_daily_AR_pct,color=colors)
    axs[0].axvline(0,color='black',lw=.8)
    axs[0].set_xlabel('Sum of daily signed AR (%) — not compounded')
    axs[1].barh(chart.strategy,chart.accuracy_pct,color=colors)
    axs[1].axvline(50,color='black',lw=.8,ls='--');axs[1].set_xlabel('Stock-day accuracy (%)')
    fig.suptitle(f'E6.0 daily refit | {days} dates | development validation, not unseen test')
    fig.tight_layout();fig.savefig(OUT/'comparison.svg');plt.close(fig)
    cols=dict(strategy='策略',correct_stockdays='猜對股票日',accuracy_pct='Accuracy %',
        positive_AR_days='AR > 0 天數',days_accuracy_above_50pct='當日準確率 > 50% 天數',
        mean_AR_pct='平均 AR %',sum_daily_AR_pct='每日 AR 總和 %')
    formats={k:'{:.4f}' for k in ['mean_AR_pct','sum_daily_AR_pct']};formats['accuracy_pct']='{:.2f}'
    for k in ['correct_stockdays','positive_AR_days','days_accuracy_above_50pct']:formats[k]='{:.0f}'
    monthly_wide=monthly.pivot(index='strategy',columns='month',values='mean_AR_pct').reindex(s.strategy).reset_index()
    mcols={'strategy':'策略',**{c:f'{c} 平均 AR %' for c in monthly_wide.columns if c!='strategy'}}
    selected_boot=b[b.strategy.eq(winner.strategy)&b.baseline.isin(['H14_uniform_control','H14_raw','AlwaysDown'])]
    focus=['BCE28_return_cap99','R14_mixed','H14_uniform_control','H14_raw','H28_context']
    last=d[d.date.eq(pd.Timestamp(cfg['end'])) & d.strategy.isin(focus)].copy()
    last['AR_pct']=100*last.ar;last['accuracy_pct']=100*last.correct/last.n
    spec_rows=[]
    for spec in cfg['strategies']:
        one=fit[fit.strategy.eq(spec['name'])].iloc[0]
        spec_rows.append(dict(strategy=spec['name'],model=spec['model'],features=spec['features'],
            transform=spec['transform'],dimensions=int(one.expanded_features),weight=spec['weight']))
    report=f'''# E6.0 — 平方時間衰減與逐日預測後更新

完成日期：2026-11-12（Asia/Taipei）。本輪依使用者指定，把 **2026/09/01～{cfg['end']} 當作挑策略的 validation**；這是開發結果，不是獨立未見測試。模型選擇以本表的平均 Signed AR／每日 AR 總和為主要描述性排序，同時列出準確率與正 AR 天數。

## 實際執行結果

- 第一日訓練：2020 年起至 2026/08/31，共 **{cfg['first_training_rows']:,} 股票日**。
- Validation：**{days} 個有效日期 × 50 股 = {days*50:,} 股票日**；最新 ZIP 到 11/11，沒有 11/12 答案。
- **16 種策略 × {days} 天 = {cfg['fits_completed']} 次真正訓練**；最後一次訓練有 {cfg['last_training_rows']:,} 筆。
- 每天先預測全部 50 股並評分，再讓當日樣本進入下一天訓練；每日從頭重訓，不是用同日答案先更新再預測。
- 沒有 early stopping 或依當日 validation 答案選迭代數；所有候選在完整執行前固定。

{table(s,cols,formats)}

最高模型平均 AR：**{winner.strategy}，{winner.mean_AR_pct:+.4f}%**；每日 AR 總和 **{winner.sum_daily_AR_pct:+.4f}%**；Accuracy **{winner.accuracy_pct:.2f}%**；正 AR **{int(winner.positive_AR_days)}/{days} 天**。這是事後從 16 策略中選出的 validation 排名，不能當成下一天表現保證。

![Aggregate comparison](../results/E6.0/comparison.svg)

## 月份拆分

每欄是該月有效日期的平均 Signed AR；11 月僅到 11/11。

{table(monthly_wide,mcols,{c:'{:+.4f}' for c in monthly_wide.columns if c!='strategy'})}

## 本輪觀察與仍未解決的問題

- **保留三個候選：** BCE28_return_cap99 平均 AR 最高、正 AR 30/47 天；R14_mixed 平均 AR 接近，模擬最大回撤較小；H14_uniform_control 是等權 E4 類對照，而且三者各月份平均 AR 都為正。
- **平方時間衰減沒有普遍改善：** 相同 Huber 14 原始特徵，等權平均 AR +0.2155%，時間權重後 +0.0385%。不能因為概念上重視近期合理，就認定必然有效。
- **特徵更多也未必改善：** 同樣時間權重下，Huber context 28 平均 AR -0.0392%，低於 raw 14 的 +0.0385%；三角／多項式單獨加入 Huber 也未成功。
- **混合函數的效果依模型而異：** Ridge mixed +0.2635%，原始 Ridge -0.0086%；但 Huber mixed 僅 +0.0102%。此為 16 策略探索的觀察，不是獨立證明。
- BCE28 同時使用加權分類與 context；本輪缺少相同設定 BCE14 對照，因此不能把其優勢單獨歸功於新增市場／產業特徵。這個因果消融應另編後續實驗。
- 頭兩名相對等權 Huber 的配對 95% 區間均跨零；不宜宣稱已確定超越原方法。新增／挑選候選之後需要新的未見日期驗證。

**11/11 仍然失敗。** 下表是本輪逐日重訓版本的事後診斷，並不是原本缺少產檔設定的 12 特徵實際提交：

{table(last,dict(strategy='策略',predicted_up='預測 UP 家數',accuracy_pct='當日 Accuracy %',AR_pct='當日 AR %'),dict(accuracy_pct='{:.2f}',AR_pct='{:+.4f}'))}

所以本輪的全期排名不代表已解決 11/11 的普漲漏判問題，也不能再依 11/11 答案直接調門檻。

## 時間權重與資料處理

使用者確認「越近權重越大」。預測日 t、訓練日 s，日曆天距離 d=t−s，固定尺度 **90 日**：`w=(1+d/90)^(-2)`，每次 fit 將所有訓練股票日權重平均值正規化為 1。90 天距離的未正規化權重為 1/4，180 天為 1/9。原本 80,874 筆的第一日訓練，在純時間權重下 ESS 約 **{fit.loc[fit.strategy.eq('H14_raw'),'weight_ess'].iloc[0]:.0f} 股票日**；同日股票相關，這不是獨立市場日期數。H14_uniform_control 唯一使用等權；BCE 額外乘上訓練期絕對報酬的 P99 限幅權重再正規化。

所有補值、標準化參數都只用當天以前的訓練資料計算。非線性變換使用 time-weighted 標準化後的 z，先截到 [-10,10]；sin/cos 固定 1 rad/訓練標準差。這些三角特徵只是函數基底，沒有假定股市具備相應週期。線性模型再用訓練資料標準化展開項；raw tree 保留原始數值，只補訓練中位數。

10/23 的 50 股是無效價格，**在算 lag/rolling 前排除**，不把 -1 算成真實價格或平盤；其他被排除日期與數量見 config.json。缺少同日 US Global 觀測的值保留缺失，由訓練中位數補值；未以未來數值回填。US 變化在各欄位有效歷史觀測之間計算，跨休市可能是多個 session 的變化。

## 策略定義

{table(pd.DataFrame(spec_rows),dict(strategy='策略',model='模型',features='特徵組',transform='變換',dimensions='展開維數',weight='時間權重'))}

- H：Huber-LightGBM；R：Ridge；LR：Logistic；BCE：LightGBM 報酬加權分類。
- 所有 H/BCE 用 120 棵樹、7 葉、depth=3、min_child_samples=250、learning_rate=.04、L2=100、colsample=.8、seed=42。Ridge alpha=100；Logistic C=.1。
- base：原 E4 的 14 個欄位；no_us：刪掉 Nasdaq 報酬、VIX 變化的 12 個欄位。**此 12 特徵是新建對照，沒有重現缺少產檔程式的實際 11/11 提交版本。**
- context：base 14 + 市場昨日平均報酬／上漲比例／報酬分散度／3、5 日均值／廣度變化／5 日平均廣度 + 產業排除自身的前日平均報酬、上漲比例、外資流量 + 個股相對產業報酬 + 個股 t−2、t−3 盤中報酬與前 3 日 close-to-close 動能，共 28。
- 產業採既有名稱表事前固定的 7 大群；不是從本輪答案挑群，也不是完整 point-in-time 產業分類歷史。
- poly2：完整二次與交互項，14→119；abs：原項＋絕對值，28；trig：原項＋sin/cos，42；signed_square：原項＋z×abs(z)，28；mixed：原項＋abs＋有方向平方＋sin/cos＋5 個固定交互項，75。
- H14_uniform_control 是相同新流程下的 E4 類基準，訓練範圍、資料清理與套件環境已不同於原七段 WF；不能把兩個期間的 AR 直接比較。

## 指標定義與不確定性

- 單日 AR：`mean_50((2*prediction-1)*realized_return)`；回歸以預測報酬 > 0 判 UP，分類以輸出 >= .5 判 UP。
- 全期間平均 AR：全部股票日平均；本輪每天 50 股，因此也等於每日 AR 平均。
- 每日 AR 總和：單日 AR 加總；**沒有額外乘 50，也不是複利報酬**。示意複利另存 summary.csv，未扣成本。
- 「正 AR 天數」、「當日 Accuracy >50% 天數」、「50 股全猜對天數」分開記錄，避免用含糊的「猜對幾天」。多數方向正確天數用預測 UP 比例 >50% 是否等於真實 UP 比例 >50%；平手歸非 UP 多數。
- 以交易日配對、連續 5 個有效日期的 circular moving-block bootstrap，3,000 次；未修正多策略搜尋偏差，只有 {days} 日期，區間僅探索性。

最高 AR 模型的配對增益區間（百分點）：

{table(selected_boot,dict(baseline='對照',mean_delta_pp='平均增益 pp',ci95_low_pp='95% 下界',ci95_high_pp='95% 上界'),dict(mean_delta_pp='{:+.4f}',ci95_low_pp='{:+.4f}',ci95_high_pp='{:+.4f}'))}

## 可得性與驗證界線

日期上的先預測後更新已驗證；**US 原始發布時戳、假期對齊與資料後續修訂尚未全面稽核**，因此不能宣稱完整重現歷史 09:00 真正可得資訊。修訂後 ZIP 的日期因果性不等於 point-in-time 無洩漏。

這輪使用者明確允許 9 月起的結果用於策略選擇，並讓過去 validation 日進入之後的訓練。所有這些日期因此屬開發用途；需要模型規則凍結後的未來預測，才能測試新策略泛化。

## 重跑與產物

```bash
.venv/bin/python experiments/e6_0_daily_online.py --workers 4
.venv/bin/python scripts/report_e6_0.py
```

- Git：`results/E6.0/summary.csv`、`monthly_summary.csv`、`paired_bootstrap_exploratory.csv`、`config.json`、`verification.json` 與 aggregate 圖。
- 本機忽略：`data/live/E6.0/stockday_predictions.csv`、`daily_metrics.csv`、`fit_log.csv`。
- 已通過：截斷未來資料不改變過去特徵、修改預測日收盤答案不改變當日特徵、訓練截止嚴格早於預測日、每日增加 50 訓練列、每策略每天恰好 50 筆且無重複鍵、AR／Accuracy 獨立重算、Always Up/Down 符號恆等式。
'''
    (ROOT/'docs/E6_0_DAILY_ONLINE.md').write_text(report)
    print(json.dumps(status,indent=2))
    print('Winner:',winner.strategy, 'mean_AR_pct',winner.mean_AR_pct)

if __name__=='__main__':main()
