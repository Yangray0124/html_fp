"""Create E7.4 aggregate report and verify saved results without fitting models."""
import json,re
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/E7.4'; PRIVATE=ROOT/'data/live/E7.4'

def table(frame):
    header='| '+' | '.join(frame.columns)+' |'
    return '\n'.join([header,'|'+'|'.join(['---']*len(frame.columns))+'|']+['| '+' | '.join(map(str,row))+' |' for row in frame.itertuples(index=False,name=None)])

def main():
    cfg=json.loads((OUT/'config.json').read_text());sel=json.loads((OUT/'selection.json').read_text())
    dev=pd.read_csv(OUT/'summary.csv');nov=pd.read_csv(OUT/'2026-11-13/summary.csv');monthly=pd.read_csv(OUT/'monthly_summary.csv')
    paired=pd.read_csv(OUT/'paired_comparison.csv');cumulative=pd.read_csv(OUT/'2026-11-13/cumulative_summary.csv')
    logs=pd.read_csv(PRIVATE/'fit_log.csv',parse_dates=['date','train_max_date'])
    assert len(logs)==240 and logs.groupby('strategy').size().eq(48).all()
    assert (logs.train_max_date<logs.date).all()
    for _,x in logs.groupby('strategy'):assert np.all(np.diff(x.sort_values('date').train_rows)==50)
    p=pd.read_csv(PRIVATE/'stockday_predictions.csv',dtype={'stock_id':str},parse_dates=['date'])
    scored=pd.read_csv(PRIVATE/'2026-11-13/scored_predictions.csv',dtype={'stock_id':str})
    assert len(p)==12000 and len(scored)==250
    for frame,summary,days in [(p,dev,48),(scored,nov,1)]:
        for s,x in frame.groupby('strategy'):
            row=summary[summary.strategy.eq(s)].iloc[0]
            signed=np.where(x.pred==1,x.realized_return,-x.realized_return)
            np.testing.assert_allclose(row.mean_AR_pct,100*signed.mean(),atol=1e-12)
            np.testing.assert_allclose(row.sum_daily_AR_pct,100*signed.sum()/50,atol=1e-12)
            assert row.correct_stockdays==int(x.pred.eq(x.y).sum()) and len(x)==days*50
    names={}
    for line in (ROOT/'docs/TOP50_COMPANIES_TAIEX.md').read_text().splitlines():
        m=re.match(r'\|\s*\d+\s*\|\s*(\d{4})\s*\|\s*([^|]+)',line)
        if m:names[m[1]]=m[2].strip()
    assert len(names)==50
    chosen=scored[scored.strategy.eq(sel['strategy'])].copy();chosen.insert(1,'name',chosen.stock_id.map(names));chosen.to_csv(PRIVATE/'2026-11-13/selected_scored_50stocks.csv',index=False)
    changes=pd.read_csv(PRIVATE/'2026-11-13/selected_changes_vs_D.csv',dtype={'stock_id':str});changes.insert(1,'name',changes.stock_id.map(names));changes.to_csv(PRIVATE/'2026-11-13/selected_changes_named.csv',index=False)
    contributions=scored.groupby('strategy')[['intercept_pct','yesterday_contribution_pct','night_contribution_pct','other_contribution_pct']].mean()
    contributions['mean_predicted_return_pct']=scored.groupby('strategy').score.mean()*100
    contributions.to_csv(OUT/'2026-11-13/mean_score_contributions.csv')
    selected=dev[dev.strategy.eq(sel['strategy'])].iloc[0];gain=paired[paired.strategy.eq(sel['strategy'])].iloc[0]
    n=nov[nov.strategy.eq(sel['strategy'])].iloc[0];cum=cumulative[cumulative.strategy.eq(sel['strategy'])].iloc[0]
    rows=[]
    for rho in cfg['rho_night_grid']:
        d=dev[dev.rho_night.eq(rho)].iloc[0];v=nov[nov.rho_night.eq(rho)].iloc[0]
        rows.append({'夜盤 rho':f'{rho:g}'+('（開發選定）' if d.strategy==sel['strategy'] else ''),'48日平均AR':f'{d.mean_AR_pct:+.6f}%','日AR總和':f'{d.sum_daily_AR_pct:+.6f}%','準確率':f'{d.accuracy_pct:.4f}%','正AR天數':f'{d.positive_AR_days}/48','11/13 UP數':str(round(v.predicted_up_pct/2)),'11/13準確率':f'{v.accuracy_pct:.0f}%','11/13 AR':f'{v.mean_AR_pct:+.6f}%'})
    month_table=monthly.pivot(index='strategy',columns='month',values='mean_AR_pct').reindex(dev.strategy)
    month_table=month_table.map(lambda x:f'{x:+.6f}%').reset_index()
    contribution_table=contributions.loc[['D_rhoN1','D_rhoN0.1']].map(lambda x:f'{x:+.6f}').reset_index()
    report=f'''# E7.4 — 夜盤組正則化倍率比較與 11/13 回溯驗證

2026-11-14。完成 5 組 × 48 日 = **240 次開發擬合**，再固定選模結果，完成 **5 次 11/13 擬合**。全部 CPU，沒有新聞、GPU或平台提交。

**結論：開發平均 AR 最佳為夜盤 rho=0.1，與昨日組相同懲罰；但 11/13 猜 50 股全跌、42%正確、AR −0.121699%，低於原 D。更低懲罰沒有持續改善；不能宣稱夜盤應比昨日更重要。保留此組作開發候選，不因本次結果宣稱穩定取代原 D 或 E6 候選。**

## 固定方法與切分

沿用 E7.2 D 的70特徵：昨日／近期表現組20、其他43、夜盤6數值＋缺值旗標7。昨日組名沿用 E7.1，含前1～5日及市場／產業昨日特徵，不是只有昨日單一漲跌。

固定 lambda=1、rhoY=0.1、其他組懲罰=1，只改夜盤 rhoN={{1,0.3,0.1,0.03,0.01}}。目標為100倍開盤至收盤報酬；加權平均 MSE 加上 lambda × (rhoY × 昨日係數平方和 + rhoN × 夜盤係數平方和 + 其他係數平方和)。截距不懲罰。倍率較小代表壓縮較少，不保證正係數、偏多或實際影響大於昨日。

每次訓練使用目標日以前的有效資料；首次截至8/31。樣本權重 `(1+日曆年齡/90)^(-2)`，平均正規化為1；僅訓練集補中位數、加權標準化、z截至±10再置中。五個倍率共用同一天的預處理與Gram矩陣，各自解獨立正則化模型；每天加入前一日答案後全量重訓。

開發期9/1～11/12共48個有效日，10/23無效價格先排除；每策略2400股票日。**只以48日平均Signed AR最高選模，完全同分才選較大rhoN。** 此規則與網格先寫入config，選擇結果及雜湊存selection.json，再啟動另一個程序評估11/13。分月與單日集中度只用於解讀，未據此更改網格或刪日選模。

**資料標記：E0～E5原歷史開發紀錄保留；9/1～11/12是已檢視的開發驗證，11/13也早已開封。本次11/13是固定設定事後回溯，不是未見測試。** 程序選模未載入1113.zip，不能抹除研究者先前已看過11/13的事實。

## 五組結果

{table(pd.DataFrame(rows))}

AR為50股平均 `(2*預測-1)*(調整收盤/調整開盤-1)`；日AR總和不是複利報酬。正AR天數也不是「50股全部猜對」天數；五組在48日皆無整天50股全對。

### 分月平均 AR

{table(month_table)}

開發選定組相對原D平均改善 **{gain.mean_delta_pp:+.6f}個百分點**，5日日期區塊bootstrap、3000次、探索性95%區間 **[{gain.ci95_low_pp:+.6f}, {gain.ci95_high_pp:+.6f}]**，包含0且未校正網格選模。48日勝{gain.win_days}／負{gain.lose_days}／平{gain.tie_days}。

**11/6單日改善 {gain.largest_gain_pp:+.6f} pp，大於全期淨改善 {gain.sum_delta_pp:+.6f} pp。** 僅作集中度診斷，若暫排這一天，其餘47日平均差額 {gain.mean_delta_excluding_largest_gain_pp:+.6f} pp；正式評分沒有刪除任何有效日期。正AR天數由30降28、最差單日AR由−1.041204%降至−1.403050%，所以平均較高不代表更穩。

## 11/13 固定設定回溯

訓練截至11/12，共83,224股票日。用截至11/12的股票資料生成合成目標列，只加入已結束的11/13歸屬夜盤；期交所原檔的11/13日盤在特徵生成前移除。五組預測先保存雜湊，再讀1113.zip目標日答案，沒有重新依11/13排名選倍率。

當天實際29漲／21跌。開發選定rhoN=0.1為0 UP／50 DOWN，21/50正確，TP/FP/FN/TN=0/0/29/21。與原D相比只有兩股改判，均由正確變錯誤：

- 中租-KY（5871）：UP→DOWN，實際 +1.470588%，AR差額 −0.058824 pp。
- 遠傳（4904）：UP→DOWN，實際 +1.860465%，AR差額 −0.074419 pp。

合計比原D差 **−0.133242 pp**。另外三組rhoN=0.3、0.03、0.01也全猜跌，分數相同但連續預測值不同。全部網格11/13結果只作透明比較，**不因原D當日較好而重新命名它為本輪開發最佳**。

對照：原D +0.011543%、原C −0.358821%、夜盤落後一日 +0.190519%、AlwaysUp +0.121699%、Yesterday +0.595377%。這些既有對照均來自同一已開封日的原評估紀錄。

### 為什麼放寬夜盤卻全猜跌？

當日夜盤開收報酬其實是 **+1.148680%** 左右。模型沒有強制「夜盤漲→個股盤中漲」，而是學習各夜盤特徵與開盤至收盤報酬的條件關係。夜盤是所有個股共用的市場訊號；在目前無個股交互項的線性模型中，它當天對50股加上同一個預測位移。

以下為50股平均預測的模型分項，單位為**預測報酬百分點**，不是實現AR，也不是因果效果：

{table(contribution_table)}

從原D到選定組，夜盤項由約+0.0156轉為−0.0925；昨日項仍是更大的負向來源，約−0.7312。改正則化會讓所有相關係數一起重估，不能將總差異全歸因於夜盤單一係數。這解釋此次模型怎麼變得更偏空，沒有證明夜盤上漲會造成當日下跌。

開發期48次擬合平均的夜盤組係數L2由0.09121增至0.19614，訓練內該組加權訊號標準差由0.12767增至0.19060百分點；昨日組約0.23395。故的確放寬了夜盤，但沒有得到「夜盤實際影響必須大於昨日」的證據。組內特徵數及相關性不同，L2也不能直接當百分比重要性。

合併49日（含已開封11/13）選定組平均AR **{cum.mean_AR_pct:+.6f}%**、總和 **{cum.sum_daily_AR_pct:+.6f}%**、準確率 **{cum.accuracy_pct:.6f}%**、正AR **{cum.positive_AR_days}/49**。這仍是開發加回溯彙總，不是新的獨立測試成績。

## 驗證與限制

- 既有D程式和歷史公開資料SHA-256一致；rhoN=1逐股重現全部48日及11/13原D連續分數和二元預測。
- 首個開發日及11/13，各五組與獨立sklearn Ridge解一致。
- 每天50支唯一股票、訓練最大日期<t、相鄰有效日增加50訓練列；獨立重算AR／正確數。
- 合成11/13當日數值擾動不改變股票特徵或訓練資料；當日日盤不進公開特徵；只使用已完成夜盤的既有欄位。
- 相同訓練集上降低夜盤懲罰時，夜盤係數組範數不下降；分項貢獻精確加總為模型分數。
- 信賴區間以日期重抽樣，避免把同日50支股票當成50個獨立夜盤訊號。
- 夜盤結束時間有官方交易制度支持；歷史下載的發布／修訂快照、教師指標與global來源限制沿用E7.2，不宣稱已完成全部point-in-time稽核。

## 重現與產物

```bash
.venv/bin/python experiments/e7_4_night_penalty.py --stage dev
.venv/bin/python experiments/e7_4_night_penalty.py --stage nov13
.venv/bin/python scripts/report_e7_4.py
```

Git保存`results/E7.4/`彙總、config、選模鎖定檔及稽核；本機gitignored `data/live/E7.4/`保存逐股預測、每日分數、訓練紀錄與分組貢獻。11/13選定組50股對照：`data/live/E7.4/2026-11-13/selected_scored_50stocks.csv`。沒有使用新聞、沒有新下載、沒有未來交易日預測或正式提交。
'''
    # Use measured night return rather than a manually rounded placeholder.
    align=pd.read_csv(PRIVATE/'2026-11-13/public_alignment.csv');value=100*align[align.date.eq('2026-11-13')].iloc[0].tx_night_return
    report=report.replace('+1.148680%',f'{value:+.6f}%')
    (ROOT/'docs/E7_4_NIGHT_PENALTY.md').write_text(report)
    checks=dict(fit_count=240,nov13_fit_count=5,development_stock_predictions=12000,nov13_stock_predictions=250,train_cutoffs=True,plus_50_rows_each_valid_day=True,independent_saved_metric_recalculation=True,selected_strategy=sel['strategy'])
    (OUT/'report_verification.json').write_text(json.dumps(checks,indent=2)+'\n')
    print(json.dumps(checks)); print('Report written:',ROOT/'docs/E7_4_NIGHT_PENALTY.md')

if __name__=='__main__':main()
