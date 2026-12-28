"""Audit and report E7.5 validation selection and opened November test."""
import hashlib,json,re
from pathlib import Path
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/E7.5';PRIVATE=ROOT/'data/live/E7.5'
NAMES={'Market_only':'純市場','Residual_Ridge':'純個股 Ridge（消融）','Residual_Huber':'純個股 Huber（消融）','MarketStock_Ridge':'市場＋個股 Ridge','MarketStock_Huber':'市場＋個股 Huber','Direct_Huber':'相同特徵直接 Huber','D_matched':'原 D（匹配資料）','D_night01_matched':'夜盤 rho=.1（匹配資料）','AlwaysDown':'Always Down','AlwaysUp':'Always Up','Yesterday':'跟昨天'}

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def table(df):
    return '\n'.join(['| '+' | '.join(df.columns)+' |','|'+'|'.join(['---']*len(df.columns))+'|']+['| '+' | '.join(map(str,x))+' |' for x in df.itertuples(index=False,name=None)])

def main():
    sel=json.loads((OUT/'selection.json').read_text());cfgs={s:json.loads((OUT/s/'config.json').read_text()) for s in ['validation','test']}
    frames={};summaries={};daily={};audit={}
    for stage,n in [('validation',39),('test',10)]:
        cfg=cfgs[stage];assert cfg['completed'] and cfg['days_completed']==n
        for path,h in cfg['source_sha256'].items():assert sha(ROOT/path)==h,path
        assert cfg['selection_sha256']==sha(OUT/'selection.json')
        x=pd.read_csv(PRIVATE/stage/'stockday_predictions.csv',parse_dates=['date'],dtype={'stock_id':str})
        assert len(x)==n*50*11 and not x.duplicated(['strategy','date','stock_id']).any()
        assert x.groupby(['strategy','date']).stock_id.nunique().eq(50).all()
        assert (x.date.dt.month.isin([9,10]) if stage=='validation' else x.date.dt.month.eq(11)).all()
        summary=pd.read_csv(OUT/stage/'summary.csv');d=pd.read_csv(PRIVATE/stage/'daily_metrics.csv',parse_dates=['date'])
        for r in summary.itertuples():
            t=x[x.strategy.eq(r.strategy)];pnl=np.where(t.pred==1,t.realized_return,-t.realized_return)
            np.testing.assert_allclose(r.mean_AR_pct,100*pnl.mean(),atol=1e-12)
            np.testing.assert_allclose(r.sum_daily_AR_pct,100*pnl.sum()/50,atol=1e-12)
            assert r.correct_stockdays==int(t.pred.eq(t.y).sum())
        logs=pd.read_csv(PRIVATE/stage/'fit_log.csv',parse_dates=['date','train_max_date'])
        assert len(logs)==n and (logs.train_max_date<logs.date).all() and np.all(np.diff(logs.train_rows)==50)
        for record in json.loads((PRIVATE/stage/'prediction_manifest.json').read_text()):
            assert sha(PRIVATE/stage/f"predictions_{record['date']}.csv")==record['sha256']
        frames[stage]=x;summaries[stage]=summary.set_index('strategy');daily[stage]=d
        audit[stage]={'days':n,'strategies':11,'stockday_predictions':len(x),'primary_fits':int(logs.primary_fits.sum()),'first_train_rows':int(logs.train_rows.iloc[0]),'last_train_rows':int(logs.train_rows.iloc[-1]),'source_hashes':True,'prediction_hashes':True,'independent_scoring':True,'strict_train_cutoffs':True,'train_grows_50_rows_per_day':True}
    assert sel['validation_summary_sha256']==sha(OUT/'validation/summary.csv')
    vs,ts=summaries['validation'],summaries['test'];picked=sel['selected_new_strategy'];split=sel['selected_decomposed_strategy']
    rows=[]
    for strategy in vs.sort_values('mean_AR_pct',ascending=False).index:
        v,t=vs.loc[strategy],ts.loc[strategy]
        rows.append({'策略':NAMES[strategy]+(' ★' if strategy==picked else ''),'9–10月平均AR':f'{v.mean_AR_pct:+.6f}%','V正AR日':f'{int(v.positive_AR_days)}/39','11月平均AR':f'{t.mean_AR_pct:+.6f}%','T日AR總和':f'{t.sum_daily_AR_pct:+.6f}%','T準確率':f'{t.accuracy_pct:.2f}%','T正AR日':f'{int(t.positive_AR_days)}/10'})
    pd.DataFrame(rows).to_csv(OUT/'validation_test_comparison.csv',index=False)
    comp={s:json.loads((OUT/s/'component_summary.json').read_text()) for s in ['validation','test']}
    cr=[]
    for s,label in [('validation','9–10月 validation'),('test','11月 opened test')]:
        c=comp[s];cr.append({'期間':label,'市場方向正確率':f"{c['market_direction_accuracy_pct']:.2f}%",'市場MAE':f"{c['market_MAE_pct']:.4f}%",'市場RMSE':f"{c['market_RMSE_pct']:.4f}%",'個股Ridge平均日IC':f"{c['ridge_mean_daily_spearman']:.4f}",'個股Huber平均日IC':f"{c['huber_mean_daily_spearman']:.4f}"})
    chosen=frames['test'][frames['test'].strategy.eq(picked)].copy()
    names={}
    for line in (ROOT/'docs/TOP50_COMPANIES_TAIEX.md').read_text().splitlines():
        m=re.match(r'\|\s*\d+\s*\|\s*(\d{4})\s*\|\s*([^|]+)',line)
        if m:names[m[1]]=m[2].strip()
    chosen['name']=chosen.stock_id.map(names);chosen['correct']=chosen.pred.eq(chosen.y);chosen['signed_contribution_pct']=100*(2*chosen.pred-1)*chosen.realized_return
    chosen.to_csv(PRIVATE/'test/selected_scored_stockdays.csv',index=False)
    day=daily['test'];date_rows=[]
    for dt in sorted(day.date.unique()):
        sub=day[day.date.eq(dt)].set_index('strategy');a=sub.loc[picked]
        date_rows.append({'日期':str(pd.Timestamp(dt).date()),'實際UP':int(a.actual_up),'選定模型UP':int(a.predicted_up),'選定模型正確':f'{int(a.correct)}/50','選定AR':f'{100*a.ar:+.6f}%','分層Huber AR':f"{100*sub.loc['MarketStock_Huber','ar']:+.6f}%",'原D AR':f"{100*sub.loc['D_matched','ar']:+.6f}%"})
    pd.DataFrame(date_rows).to_csv(OUT/'test_daily_comparison.csv',index=False)
    pair=pd.read_csv(OUT/'test/paired_comparison.csv');pr=[]
    for strategy,baseline in [('MarketStock_Ridge','D_matched'),('MarketStock_Huber','D_matched'),('MarketStock_Huber','Direct_Huber')]:
        r=pair[pair.strategy.eq(strategy)&pair.baseline.eq(baseline)].iloc[0]
        pr.append({'比較':NAMES[strategy]+' − '+NAMES[baseline],'平均差(pp)':f'{r.mean_delta_pp:+.6f}','探索性95%區間':f'[{r.ci95_low_pp:+.6f}, {r.ci95_high_pp:+.6f}]','勝/負/平':f'{r.win_days}/{r.lose_days}/{r.tie_days}','最大改善日':r.largest_gain_date,'該日改善(pp)':f'{r.largest_gain_pp:+.6f}'})
    incomplete=cfgs['validation']['data_audit']['excluded_incomplete_feature_dates']
    report=f'''# E7.5 — 市場＋個股分層模型實測

執行日期：**2026-11-16（Asia/Taipei）**。本報告取代設計稿的舊日期切分；原設計保留作歷史紀錄。

**使用者新切分：初始train截至8/31，9–10月validation，11月test。** 本機最新資料1113.zip，因此實際validation為9/1–10/30共39日，test為11/2–11/13共10日。10/23全50股無效價格排除。沒有11/16答案或實盤預測。

**Validation選出的新模型：{NAMES[picked]}；兩個分層模型中選出：{NAMES[split]}。** 選擇僅由本輪9–10月平均Signed AR決定，驗證摘要與selection.json在test程序啟動前凍結。11月結果只報告，沒有據此改模型或重選。

**結果：選定模型11月平均AR {ts.loc[picked].mean_AR_pct:+.6f}%、總和 {ts.loc[picked].sum_daily_AR_pct:+.6f}%、準確率 {ts.loc[picked].accuracy_pct:.2f}%，未通過此回溯test；匹配原D平均AR {ts.loc['D_matched'].mean_AR_pct:+.6f}%。本輪不取代D，也不依11月排名改選較低夜盤懲罰。**

## 已完成工作及切分限制

- 39日validation×每日6個主要模型＝234次擬合；10日test×6＝60次，合計**294次主要擬合**，另有首日smoke、資料載入修正後完整validation重現及獨立線性核對。所有工作CPU，沒有GPU或新新聞。
- 每個日期產生8個模型／消融策略＋3個簡單基準，共11策略。模型共享市場及殘差子模型，故策略數不等於擬合數。
- 保留原使用者逐日更新規則：預測t時只用日期<t；t收盤後答案才可加入下一天。**November test也按此方式更新訓練樣本**，模型結構／超參數／選擇固定；這是線上逐日test，不是10/31一次訓練後整月固定權重。11月第一天可訓練全部已結束的9–10月資料。
- 11月先前已檢視並影響研究方向，所以只能稱**已開封回溯test**。重新切分不能恢復獨立性；本次沒有真正未見的前瞻成績。E0～E5歷史開發結果保留不覆寫。
- validation載入1112.zip時先截到10/31，特徵／模型均不含11月行。test沿用1112.zip歷史，只從1113.zip追加11/13。共用日期的股票及global值一致；1113另補四個舊日期的200筆無效股票占位及有效global資料，為維持歷史快照一致，本輪不回填這些新增舊日期，詳見snapshot_append_audit.json。

## 模型與資料

市場目標m為固定課程50股等權調整後開盤至收盤報酬；它不是TAIEX。個股目標u=r−m。市場模型每天一筆，個股模型共用所有股票樣本。預測個股殘差跨50股置中，再加回預測市場報酬，>0判UP；當日真實m不進預測。

市場21欄＝夜盤7＋global7＋市場歷史7。個股54欄＝E7.1的63欄扣global7與純市場2。補值、加權標準化、z截尾只擬合訓練資料，個股最後按日期置中。市場／個股Ridge的平均損失lambda皆固定1。Huber-LightGBM沿用120樹、7葉、深度3、min_child_samples=250、lr=.04、L2=100、colsample=.8、alpha=.9、seed42。全部樣本使用90日尺度平方時間衰減，無新參數網格。

直接Huber使用與分層模型相同的21＋54欄及相同樹設定，直接預測r；原D與夜盤rho=.1對照使用原70特徵、固定原參數，但訓練樣本與本實驗匹配。純個股策略是市場項設0的消融，未列入主要選模候選。主要候選依序為純市場、分層Ridge、分層Huber、直接Huber；同分按此順序選較簡單者。

完整性稽核排除**{len(incomplete)}個歷史49股日期**，日期明列config；各模型使用相同完整50股訓練集合。9/1首次{audit['validation']['first_train_rows']:,}股票日，10/30最後{audit['validation']['last_train_rows']:,}；test第一日{audit['test']['first_train_rows']:,}，11/13最後{audit['test']['last_train_rows']:,}。歷史合法單股觀測仍可形成後續lag，缺值以訓練規則處理。原D匹配結果可能與先前使用不完整日期的原分數不同，不混稱同一實驗。

## 全部結果

★為validation選定的新模型；表格按validation AR排序，沒有按test挑贏家。

{table(pd.DataFrame(rows))}

日AR總和為各日50股平均Signed AR之和，不是複利報酬。正AR日數不是50股全猜對的天數。所有策略完整準確率、上漲召回率、整批同向天數、最差日及月別結果在CSV，失敗策略保留。

## 11月逐日結果

{table(pd.DataFrame(date_rows))}

這些日期全部按「預測→評分→下一日訓練」處理，沒有拿同日標籤當市場訊號。詳細逐股選定模型對照留本機`data/live/E7.5/test/selected_scored_stockdays.csv`。

## 市場與個股分項診斷

{table(pd.DataFrame(cr))}

市場方向是50股平均報酬正負，不等於上漲家數是否過半。IC是每日期預測／實際個股超額報酬的Spearman相關，常數輸出不硬填0；有效日期數保存在component_summary.json。預測市場值與個股置中誤差另存component_daily.csv。

### 失敗機制與單日反例

同一個個股Ridge、完全相同殘差預測，將市場項設0時test平均AR為 **{ts.loc['Residual_Ridge'].mean_AR_pct:+.6f}%**；加入模型預測市場項後為 **{ts.loc['MarketStock_Ridge'].mean_AR_pct:+.6f}%**，差額 **{ts.loc['MarketStock_Ridge'].mean_AR_pct-ts.loc['Residual_Ridge'].mean_AR_pct:+.6f} pp**。因此本次共同市場位移造成的改判確實拉低成績，但不能據此宣稱未來市場項永遠無用或純個股已獨立勝出。

市場分支11月只猜對4/10日方向，且幅度預測不足。11/11預測市場約−0.5786%，實際+1.4492%，最終只猜1股UP，11/12反過來預測市場+0.2673%，實際−2.4345%，猜49股UP，分層Ridge當日AR−2.041859%。個股排序也不是每天穩定，部分日期IC為負。不能只把所有失敗歸因於同一個特徵。

11/13分層Ridge反而15股UP、30/50正確（60%）、AR+0.657548%，Huber+0.894256%；但整個11月test仍負。這正是需要整段test、不能只看11/13挑策略的原因。

目前可保留分層結構作診斷工具；要改市場模型或合併權重，應另開下一實驗並明確記錄本次11月又被檢視，不能在相同test反覆修到變好後宣稱獨立驗證。分層線性模型與匹配加法Ridge等價，本輪較舊D的差別還包含特徵與正則化，不能將validation改善單獨歸因於拆模型。

## 分層相對對照的11月差額

{table(pd.DataFrame(pr))}

5日期區塊bootstrap、3000次，僅10個test日期且已開封，區間只供探索性解讀，不能視為獨立確認。最大單日改善與排除該日的描述性平均差額均保留在paired_comparison.csv；正式分數沒有刪除不利日期。

## 已通過檢查

- 兩階段線性模型與匹配單一Ridge數值等價、跨組Gram矩陣為0；因此線性拆分本身不能冒稱新增訊號。
- 首個validation及test日期與獨立sklearn解一致；殘差標籤／特徵／預測置中，分層50股平均預測等於市場預測。
- 特徵前綴不變性；擾動目標日股票欄位、global及同日日盤不影響目標日特徵或過去訓練標籤。推論函式收到的資料已移除當日真實r、m、u和y。
- 每個日期50支唯一股票，訓練日期嚴格<t，相鄰有效日增加50筆；逐日預測先寫檔與雜湊再合併答案。
- validation選擇鎖定檔、輸入及實驗程式雜湊一致；獨立重算39日／10日所有策略AR與正確數。

夜盤歷史下載發布／修訂、教師global時間與指標定義的既有限制仍在；沿用global來源日期<t及官方夜盤最晚05:00結束界線，不宣稱完整盤前快照已恢復。

## 重現

```bash
.venv/bin/python experiments/e7_5_market_stock.py --stage validation
.venv/bin/python experiments/e7_5_market_stock.py --stage test
.venv/bin/python scripts/report_e7_5.py
```

`--smoke`僅首日試跑，獨立輸出資料夾、不寫選模鎖定檔。Git保存`results/E7.5/{{validation,test}}/`彙總與來源紀錄；逐股與逐日私有檔置於gitignored `data/live/E7.5/`。已完成訓練，不是舊設計稿的待執行狀態。
'''
    (ROOT/'docs/E7_5_MARKET_STOCK_RESULTS.md').write_text(report)
    (OUT/'verification.json').write_text(json.dumps(dict(stages=audit,selection_hash=sha(OUT/'selection.json'),validation_summary_hash=True,all_source_and_prediction_hashes=True),indent=2)+'\n')
    print('Selection:',picked,'decomposed:',split);print(table(pd.DataFrame(rows)));print(table(pd.DataFrame(cr)))

if __name__=='__main__':main()
