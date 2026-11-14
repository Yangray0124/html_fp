"""Independent checks and aggregate report for E7.1."""
from pathlib import Path
import json
import sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/E7.1';PRIVATE=ROOT/'data/live/E7.1'

def main():
    config=json.loads((OUT/'config.json').read_text());assert config['completed']
    sys.path.insert(0,str(ROOT/'experiments'))
    from e7_1_grouped_ridge import features,read_inputs
    raw,g,_=read_inputs(ROOT/'data/fin_pred_data.zip',ROOT/'data/1112.zip',pd.Timestamp('2026-11-12'))
    original,cols,_=features(raw,g);changed=raw.copy();idx=changed.date.eq(pd.Timestamp('2026-11-12'))
    changed.loc[idx,'etl:adj_open']*=.9
    changed.loc[idx,'etl:adj_close']=changed.loc[idx,'etl:adj_open']*1.03
    changed.loc[idx,'etl:adj_high']=changed.loc[idx,'etl:adj_close'];changed.loc[idx,'etl:adj_low']=changed.loc[idx,'etl:adj_open'];changed.loc[idx,'y']=1
    mutated,_,_=features(changed,g)
    pd.testing.assert_frame_equal(original.loc[original.date.eq(pd.Timestamp('2026-11-12')),cols].reset_index(drop=True),mutated.loc[mutated.date.eq(pd.Timestamp('2026-11-12')),cols].reset_index(drop=True))
    p=pd.read_csv(PRIVATE/'stockday_predictions.csv',dtype={'stock_id':str});logs=pd.read_csv(PRIVATE/'fit_log.csv')
    s=pd.read_csv(OUT/'summary.csv');monthly=pd.read_csv(OUT/'monthly_summary.csv');daily=pd.read_csv(PRIVATE/'daily_metrics.csv')
    assert np.isfinite(p[['score','realized_return']]).all().all()
    assert p.pred.isin([0,1]).all();assert (logs.train_max_date<logs.date).all()
    full_logs=logs[logs.strategy.str.startswith(('B_','C_'))].copy()
    full_logs['lambda']=full_logs.strategy.str.extract(r'lambda([^_]+)')[0].astype(float)
    full_logs['rho']=full_logs.strategy.str.extract(r'rho(.+)$')[0].astype(float)
    for _,row in full_logs.groupby(['date','lambda']):
        assert (row.sort_values('rho').yesterday_coef_norm.diff().dropna()<=1e-9).all()

    for name,g in logs.groupby('strategy'):assert g.sort_values('date').train_rows.diff().dropna().eq(50).all()
    for name,g in p.groupby('strategy'):
        row=s[s.strategy.eq(name)].iloc[0]
        assert np.isclose(row.mean_AR_pct,100*((2*g.pred-1)*g.realized_return).mean())
        assert row.correct_stockdays==g.pred.eq(g.y).sum()
    checks=dict(rho_increases_reduce_yesterday_coefficient_norm=True,current_open_perturbation=True,finite_values=True,strict_training_cutoff=True,training_growth_50_per_date=True,
        independent_AR_accuracy=True,model_fits=len(logs),stockday_predictions=len(p),validation_days=config['days'])
    (OUT/'verification.json').write_text(json.dumps(checks,indent=2)+'\n')
    grid=s[s.strategy.str.match(r'^[ABC]_lambda')].copy()
    grid['group']=grid.strategy.str[0];grid['lambda']=grid.strategy.str.extract(r'lambda([^_]+)')[0].astype(float)
    grid['rho']=grid.strategy.str.extract(r'rho(.+)$')[0].astype(float)
    grid.sort_values(['lambda','group','rho']).to_csv(OUT/'parameter_grid.csv',index=False)
    full=grid[grid.group.ne('A')].pivot(index='lambda',columns='rho',values='mean_AR_pct')
    aa=grid[grid.group.eq('A')].set_index('lambda').mean_AR_pct
    fig,axes=plt.subplots(1,2,figsize=(12,4.5))
    for lam,row in full.iterrows():axes[0].plot(row.index,row.values,marker='o',label=f'lambda={lam:g}')
    axes[0].set_xscale('log');axes[0].axvline(1,color='gray',linestyle=':');axes[0].axhline(0,color='gray',linewidth=.6)
    axes[0].set(xlabel='rho (lower = weaker penalty on yesterday features)',ylabel='Mean signed AR (%)',title='B / C: same features, different group penalty');axes[0].legend()
    axes[1].plot(aa.index,aa.values,marker='o',label='A: yesterday only');axes[1].plot(full.index,full[1.].values,marker='o',label='B: all features, rho=1')
    axes[1].set_xscale('log');axes[1].axhline(0,color='gray',linewidth=.6);axes[1].set(xlabel='lambda',ylabel='Mean signed AR (%)',title='Matched regularization strength');axes[1].legend()
    fig.suptitle('E7.1 | Sep 1 - Nov 12, 2026 | opened development validation');fig.tight_layout();fig.savefig(OUT/'rho_comparison.svg');plt.close(fig)
    bests=grid.sort_values('mean_AR_pct',ascending=False).groupby('group',sort=True).head(1).sort_values('group')
    selected=bests.strategy.tolist()+['R14_mixed','BCE28_return_cap99','H14_uniform_control','Transition_sector','Yesterday']
    lines=['# E7.1 — 昨日特徵與分組 Ridge 正則化','',
        '依使用者要求實測 A／B／C 與不同 rho。所有結果均是已開封的開發驗證；本次沒有訓練 Elastic Net 或加入外部資料。','',
        f'期間 2026/09/01～11/12，{config["days"]} 個有效日期；每策略每日 50 股。4 個 lambda ×（A + 6 個全特徵 rho）= 28 組，完成 {len(logs)} 次逐日重訓。初始 train 截至 8/31；每天只用日期 < t 的資料訓練，下一天才加入 t 的結果。','',
        f'A 使用 **{len(config["feature_groups"]["yesterday"])} 個昨日結果特徵**；B/C 使用 **{sum(map(len,config["feature_groups"].values()))} 個特徵**。B 是 rho=1；C 的 rho<1 降低昨日組懲罰，rho>1 加強昨日組懲罰。C 與 B 的特徵、補值、標準化、截斷、樣本和權重均相同，僅 penalty 不同。','',
        '## 方法','',
        '- 目標：100 × 當日還原收盤／還原開盤報酬；預測 >0 記 1，否則 0。',
        '- 目標函數：加權平均平方誤差 + lambda × [rho × 昨日組係數平方和 + 其他組係數平方和]，截距不懲罰。',
        '- lambda 固定網格 0.001、0.01、0.1、1；rho 固定網格 0.1、0.25、0.5、1、2、4。與 E6 sklearn alpha 的單位不同：本次 alpha=lambda×sum(weights)。',
        '- 時間權重 (1+日曆距離/90)^(-2)，訓練平均值正規化為 1。訓練中位數補值、加權均值／標準差標準化、z 截至 [-10,10]；最後加權去中心以處理截距。任何 rho 下均使用同一份標準化結果。',
        '- 所有個股量價、法人、技術指標落後至少一個有效股票日期。六個 global 欄位只取老師標記日期嚴格早於 t 的資料；因此美股也比舊 E6 同日期對齊更保守。不得把 E6 差異全部歸因於特徵數或 rho。',
        '- 老師技術指標參數／價格基準未明：保留 RSI，SMA 用變化率、MACD/SMA、ATR/SMA、布林上下軌/中軌與中軌變化；避免直接將還原價格與未知基準 SMA 相除。所有指標仍需既有快照可得性假設。',
        '- 無效價格 10/23 在 lag 前排除；缺昨日資料的初始列不訓練。未使用當日 y 或當日行情作輸入。',
        '- rho 是係數懲罰比例，不是強制預測跟隨昨日的機率，也不保證昨日組係數一定變大。相關特徵的係數不可直接解讀為因果重要性。','',
        '## 完整平均 AR 網格（%）','','| lambda | A：昨日組 | C rho=.1 | C rho=.25 | C rho=.5 | B rho=1 | C rho=2 | C rho=4 |','|---:|---:|---:|---:|---:|---:|---:|---:|']
    for lam,row in full.iterrows():lines.append(f'| {lam:g} | {aa.loc[lam]:+.6f} | '+' | '.join(f'{v:+.6f}' for v in row.values)+' |')
    lines+=['','## 每組開發最佳與原候選','','以下每組最佳是用這 48 日選出，具有選模偏差；完整網格如上，不只呈現勝者。每日 AR 總和不是複利。','',
        '| 策略 | 平均 AR % | 日 AR 總和 % | 準確率 % | 正 AR 日期 |','|---|---:|---:|---:|---:|']
    for name in selected:
        r=s[s.strategy.eq(name)].iloc[0];lines.append(f'| {name} | {r.mean_AR_pct:+.6f} | {r.sum_daily_AR_pct:+.6f} | {r.accuracy_pct:.4f} | {r.positive_AR_days}/{r.days} |')
    mp=monthly.pivot(index='strategy',columns='month',values='mean_AR_pct')
    lines+=['','## 分月平均 AR %','','| 策略 | 9 月 | 10 月 | 11 月截至 12 日 |','|---|---:|---:|---:|']
    for name in selected:lines.append('| '+name+' | '+' | '.join(f'{v:+.6f}' for v in mp.loc[name].values)+' |')
    bs=pd.read_csv(OUT/'paired_bootstrap_exploratory.csv')
    lines+=['','## 配對比較與不確定性','','按日期配對、5 日循環區塊 bootstrap 3,000 次。每個 C 對相同 lambda 的 B；每個 B 對相同 lambda 的 A。未校正 28 組搜尋，均屬探索性區間。完整值見 paired_bootstrap_exploratory.csv。','',
        '| 策略 | 比較對象 | 平均差額 pp | 95% 區間 pp |','|---|---|---:|---|']
    for r in bs[bs.strategy.isin(bests.strategy)].itertuples():lines.append(f'| {r.strategy} | {r.baseline} | {r.mean_delta_pp:+.6f} | [{r.ci95_low_pp:+.6f}, {r.ci95_high_pp:+.6f}] |')
    lines+=['','## 特徵清單','','昨日組：'+', '.join(config['feature_groups']['yesterday'])+'。','','其他組：'+', '.join(config['feature_groups']['other'])+'。','',
        '## 驗證與重現','',
        '通過三個日期（9/1、10/27、11/12）的前綴不變性，以及修改所有當日個股非鍵欄位與當日全球數值不影響當日特徵。全部 28 設定的第一日閉式解，均與獨立 sklearn 欄縮放 Ridge 解一致。另檢查 train 日期、逐日增加 50 列、預測唯一性、跨策略實際值一致、AR 和準確率重算。',
        '歷史發布時間與修訂資料仍未完成稽核，保守日期落後不等於完整盤前可用性保證。此期間已看過，沒有新獨立測試；未生成未來提交。','',
        '```sh','.venv/bin/python experiments/e7_1_grouped_ridge.py','.venv/bin/python scripts/report_e7_1.py','```','',
        '來源與程式 SHA-256 見 config.json。需要原始 ZIP 與 E7.0 私有預測檔作控制組；原始及逐日／逐股資料僅保存在 gitignored data/live/E7.1。','',
        '![rho comparison](../results/E7.1/rho_comparison.svg)','']
    (ROOT/'docs/E7_1_GROUPED_RIDGE.md').write_text('\n'.join(lines))
    print(full.to_string());print(bests[['strategy','mean_AR_pct','accuracy_pct','positive_AR_days']].to_string(index=False));print(checks)

if __name__=='__main__':main()
