"""Verify and document E7.2 fixed C versus free public information D."""
from pathlib import Path
import json,hashlib,importlib.metadata
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/E7.2';PRIVATE=ROOT/'data/live/E7.2/evaluation'

def main():
    cfg=json.loads((OUT/'config.json').read_text());assert cfg['completed']
    p=pd.read_csv(PRIVATE/'stockday_predictions.csv',dtype={'stock_id':str});f=pd.read_csv(PRIVATE/'fit_log.csv')
    s=pd.read_csv(OUT/'summary.csv');m=pd.read_csv(OUT/'monthly_summary.csv');daily=pd.read_csv(PRIVATE/'daily_metrics.csv');b=pd.read_csv(OUT/'paired_bootstrap_exploratory.csv')
    assert (f.train_max_date<f.date).all()
    for name,g in f.groupby('strategy'):assert g.sort_values('date').train_rows.diff().dropna().eq(50).all()
    for name,g in p.groupby('strategy'):
        row=s[s.strategy.eq(name)].iloc[0]
        assert int(g.pred.eq(g.y).sum())==row.correct_stockdays
        assert np.isclose(row.mean_AR_pct,100*((2*g.pred-1)*g.realized_return).mean())
    actual=p.groupby(['date','stock_id']).realized_return.agg(['min','max']);np.testing.assert_allclose(actual['min'],actual['max'],rtol=0,atol=1e-14)
    assert p.groupby(['date','stock_id']).y.nunique().eq(1).all()
    check=dict(strict_train_cutoff=True,train_grows_50_each_day=True,independent_AR_accuracy=True,consistent_actuals=True,
        versions={k:importlib.metadata.version(k) for k in ['numpy','pandas','scipy','scikit-learn','matplotlib']},report_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (OUT/'verification.json').write_text(json.dumps(check,indent=2)+'\n')
    manifest=json.loads((ROOT/'data/live/E7.2/taifex/manifest.json').read_text())
    # Contains request parameters, hashes and times only, no raw private course records.
    (OUT/'public_source_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
    pivot=daily.pivot(index='date',columns='strategy',values='ar').sort_index()
    fig,ax=plt.subplots(figsize=(10,4.5))
    for name in ['C_control','D_public_night','D_public_lagged']:ax.plot(pd.to_datetime(pivot.index),100*pivot[name].cumsum(),label=name)
    ax.axhline(0,color='gray',linewidth=.7);ax.set(title='E7.2 | Opened development validation through Nov 12',ylabel='Sum of daily signed AR (%) - not compound return');ax.legend();fig.autofmt_xdate();fig.tight_layout();fig.savefig(OUT/'comparison.svg');plt.close(fig)
    main=s.set_index('strategy').loc['D_public_night'];control=s.set_index('strategy').loc['C_control']
    gain=100*(pivot.D_public_night-pivot.C_control);top_date=gain.idxmax();top_gain=gain.max()
    concentration=dict(net_sum_daily_gain_pp=float(gain.sum()),largest_gain_date=top_date,largest_gain_pp=float(top_gain),
        win_dates=int((gain>1e-12).sum()),loss_dates=int((gain< -1e-12).sum()),ties=int((gain.abs()<=1e-12).sum()),
        interpretation='Largest single-day gain exceeds total net gain. Diagnostic only; no observations removed or parameters changed.')
    (OUT/'gain_concentration.json').write_text(json.dumps(concentration,indent=2)+'\n')
    lines=['# E7.2 — D：固定 C 加入免費公開台指期夜盤','',
        '**本次 D 的意思是加入公開資訊，不是先前尚未執行的 Elastic Net 提案。** 使用者同意測試免費、可重現的外部資訊。11/13 結果先前已經看過，不能恢復為未見；本實驗只載入原始資料與 1112.zip，不載入 1113.zip，不使用 11/13 結果挑特徵、模型或參數。','',
        f'固定 lambda=1、rho=.1、90 日平方時間衰減。C 為 63 特徵，D 為 70 特徵（新增 6 個夜盤數值＋1 個缺值旗標）；9/1～11/12 共 48 個有效日期，每天只訓練日期 < t。C／D／保守落後版本各 48 次，共 {cfg["fits_completed"]} 次擬合，沒有參數搜尋。','',
        f'**D 平均 AR {main.mean_AR_pct:+.6f}%；固定 C {control.mean_AR_pct:+.6f}%；差額 {main.mean_AR_pct-control.mean_AR_pct:+.6f} 個百分點。** 僅為已開封開發期間結果，不能宣稱獨立泛化改善。','',
        '## 取得資料與時間對齊','',
        '- 免費官方來源：[期交所每日行情下載](https://www.taifex.com.tw/cht/3/futDailyMarketView)，以其公開表單 POST 到 futDataDown，不需帳號、API key 或付費。每次查詢不超過一個月。',
        f'- 實際取得 {len(manifest)} 個月份查詢檔，2019/12～2026/11/12，共 '+str(len(pd.read_csv(ROOT/'data/live/E7.2/taifex/TX_all.csv')))+' 筆 TX 合約／日夜盤紀錄。raw bodies 保存在 data/live/E7.2/taifex；每次請求參數、HTTP 狀態、取得時間與 SHA-256 見 public_source_manifest.json。',
        '- 官方說明：夜盤交易日期是交易量歸屬日期，例如標記 7/4 的夜盤，對應 7/3 15:00～7/4 05:00。週末／假期可能更早結束；以歸屬日期當天 05:00 作保守最晚結束時間，早於 08:55 預測截止。',
        '- [期交所交易及行情揭露規則](https://www.taifex.com.tw/cht/4/tradingAndMargingControl)說明盤中揭露價格、最高最低及交易量；夜盤價格已在當次夜盤交易時可見。這支持資訊發生於盤前，但目前下載的歷史檔並非當時保留的快照，不能宣稱完成所有修訂／發布時間稽核。',
        '- 只取「盤後」時段的當次開高低收與成交量，選已成交且價格有效的最近月契約；不能用當天日盤成交量來選主力合約。',
        '- 需要日盤參考價時，僅使用同一契約、日期嚴格早於 t 的日盤收盤價。當日日盤價量、當日結算價／未平倉量、歷史最高最低與最佳五檔均不使用。',
        '- 公開資料數值型特徵與其他非昨日組相同，懲罰係數為 lambda；訓練中位數、加權標準化、z 限制 ±10 和截距處理均沿用 C。','',
        '## 新增特徵','',
        '| 特徵 | 定義 |','|---|---|',
        '| 夜盤報酬 | 夜盤收盤 / 夜盤開盤 − 1 |',
        '| 相對前次日盤報酬 | 夜盤收盤 / 同契約前次日盤收盤 − 1 |',
        '| 夜盤振幅 | (夜盤高 − 夜盤低) / 夜盤開盤 |',
        '| 夜盤收盤位置 | (夜盤收 − 夜盤低) / (夜盤高 − 夜盤低) |',
        '| 夜盤相對量 | 夜盤量 / 先前 20 個夜盤所選最近月的平均量，至少 5 筆 |',
        '| 夜盤絕對報酬 | abs(夜盤報酬) |',
        '| 缺值旗標 | 任一上述數值缺失時為 1 |','',
        f'覆蓋：初始訓練有 {cfg["coverage"]["training_dates"]} 個日期，其中 {cfg["coverage"]["training_complete_dates"]} 日外部特徵完整；驗證 {cfg["coverage"]["validation_complete_dates"]}/{cfg["coverage"]["validation_dates"]} 日完整。','',
        'D_public_lagged 是事前指定的時間敏感度對照：只取嚴格前一個歸屬日期夜盤（最多 7 日前），其他設定相同；它的資訊較舊，不與主 D 混稱。','',
        '## 結果','','| 策略 | 平均 AR % | 日 AR 總和 % | 準確率 % | 正 AR 日數 |','|---|---:|---:|---:|---:|']
    for r in s.itertuples():lines.append(f'| {r.strategy} | {r.mean_AR_pct:+.6f} | {r.sum_daily_AR_pct:+.6f} | {r.accuracy_pct:.4f} | {r.positive_AR_days}/{r.days} |')
    lines+=['','每日 AR 總和不是複利；舊候選直接使用既有逐日預測，不另調整。C_control 的 48 日分數與全部方向重現原 E7.1 C(lambda=1,rho=.1)，確認比較基準一致。','',
        f'**改善集中：** {top_date} 單日相對 C 差額 {top_gain:+.6f} 個百分點，超過全期淨改善 {gain.sum():+.6f} 個百分點。48 日中 D 勝 C {(gain>1e-12).sum()} 日、負 {(gain< -1e-12).sum()} 日、平 {(gain.abs()<=1e-12).sum()} 日。這是事後穩定性診斷，沒有刪除事件或調參。','','## 分月平均 AR %','','| 策略 | 9 月 | 10 月 | 11 月截至 12 日 |','|---|---:|---:|---:|']
    mp=m.pivot(index='strategy',columns='month',values='mean_AR_pct')
    for n in ['C_control','D_public_night','D_public_lagged','R14_mixed']:lines.append('| '+n+' | '+' | '.join(f'{v:+.6f}' for v in mp.loc[n])+' |')
    lines+=['','## 探索性不確定性','','日期配對、5 日循環區塊 bootstrap，3,000 次；未對歷次實驗與選模校正。','',
        '| 策略 | 對照 | AR 差額 pp | 95% 區間 pp |','|---|---|---:|---|']
    for r in b.itertuples():lines.append(f'| {r.strategy} | {r.baseline} | {r.mean_delta_pp:+.6f} | [{r.ci95_low_pp:+.6f}, {r.ci95_high_pp:+.6f}] |')
    lines+=['','## 新聞與公告的進度','',
        '已實測免費連線成功：期交所 OpenAPI、證交所每日重大訊息 API、中央社 RSS。這些探測回傳的是目前快照；新聞／公告尚未取得足以重建整段 2020～11/12 每天盤前版本的歷史，因此沒有加入 D，沒有把目前快照回填過去。原始探測回應保存在 data/live/E7.2/source_probe。',
        'RSS：[中央社](https://www.cna.com.tw/about/rss.aspx)；公告：[證交所 OpenAPI](https://openapi.twse.com.tw/)。若未來加入，必須保留 first_seen、發布／修改時間、原文版本和公告對應股票，不可只看最新網頁上的舊發稿日期。','',
        '## 驗證與重現','',
        '通過公開特徵的前綴不變性、修改當日日盤／未來日盤價量不改變當日公開輸入、來源結束時間早於盤前截止、嚴格訓練截止、每次新增 50 筆、獨立 sklearn 解、C 預測重現及獨立 AR／準確率重算。未生成或評分新的 11/13 預測，也未提交平台。','',
        '```sh','.venv/bin/python scripts/collect_taifex_tx.py --end 2026-11-12','.venv/bin/python experiments/e7_2_public_futures.py','.venv/bin/python scripts/report_e7_2.py','```','',
        '![D comparison](../results/E7.2/comparison.svg)','']
    (ROOT/'docs/E7_2_FREE_PUBLIC_FUTURES.md').write_text('\n'.join(lines))
    print(s[['strategy','mean_AR_pct','accuracy_pct','positive_AR_days']].to_string(index=False));print(b.to_string(index=False));print(check)

if __name__=='__main__':main()
