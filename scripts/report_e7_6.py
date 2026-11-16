"""Independent scoring checks and reports for E7.6 and old-strategy Nov16 replay."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import hashlib
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/E7.6';PRIVATE=ROOT/'data/live/E7.6'
NAMES={'D_control':'原 D','D_calendar':'D＋星期與資料間隔','D_calendar_monday':'D＋日曆＋星期一交互項'}
OLDNAMES={'D_original_reproduced':'早上原D（重現）','E7_4_night01_original_rows':'E7.4 夜盤rho=.1','MarketStock_Ridge':'E7.5 市場＋個股Ridge','MarketStock_Huber':'E7.5 市場＋個股Huber','Residual_Ridge':'純個股Ridge','Residual_Huber':'純個股Huber','Direct_Huber':'同特徵直接Huber','Market_only':'純市場','AlwaysDown':'Always Down'}

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def table(df):return '\n'.join(['| '+' | '.join(df.columns)+' |','|'+'|'.join(['---']*len(df.columns))+'|']+['| '+' | '.join(map(str,x))+' |' for x in df.itertuples(index=False,name=None)])
def main():
    selection=json.loads((OUT/'selection.json').read_text());frames={};summaries={};weekdays={};checks={}
    for stage,count in [('validation',39),('test',10),('nov16',1)]:
        cfg=json.loads((OUT/stage/'config.json').read_text());assert cfg['completed'] and cfg['days']==count and cfg['selection_sha256']==sha(OUT/'selection.json')
        for p,h in cfg['source_sha256'].items():assert sha(ROOT/p)==h,p
        if stage=='nov16':assert cfg['public_actual_sha256']==sha(ROOT/'data/live/E7.2_score_2026-11-16_public/public_scored_50stocks.csv')
        p=pd.read_csv(PRIVATE/stage/'stockday_predictions.csv',parse_dates=['date'],dtype={'stock_id':str});s=pd.read_csv(OUT/stage/'summary.csv').set_index('strategy')
        assert len(p)==count*50*3 and not p.duplicated(['strategy','date','stock_id']).any()
        for name,x in p.groupby('strategy'):
            pnl=np.where(x.pred==1,x.realized_return,-x.realized_return)
            np.testing.assert_allclose(s.loc[name,'mean_AR_pct'],100*pnl.mean(),atol=1e-12)
            np.testing.assert_allclose(s.loc[name,'sum_daily_AR_pct'],100*pnl.sum()/50,atol=1e-12)
            assert int(x.pred.eq(x.y).sum())==s.loc[name,'correct_stockdays']
        logs=pd.read_csv(PRIVATE/stage/'fit_log.csv',parse_dates=['date','train_max_date'])
        assert (logs.train_max_date<logs.date).all()
        for r in logs.itertuples():assert sha(PRIVATE/stage/f'unscored_{r.date.date()}.csv')==r.prediction_sha256
        if count>1:assert np.all(np.diff(logs.train_rows)==50)
        frames[stage]=p;summaries[stage]=s;weekdays[stage]=pd.read_csv(OUT/stage/'weekday_summary.csv')
        checks[stage]=dict(dates=count,stock_predictions=len(p),fits=int(logs.fits.sum()),independent_metrics=True,source_hashes=True,prediction_hashes=True)
    chosen=selection['strategy'];rows=[]
    for name in NAMES:
        v,t,n=[summaries[k].loc[name] for k in ['validation','test','nov16']]
        rows.append({'策略':NAMES[name]+(' ★' if name==chosen else ''),'9–10月平均AR':f'{v.mean_AR_pct:+.6f}%','11/2–13平均AR':f'{t.mean_AR_pct:+.6f}%','11/16暫算AR':f'{n.mean_AR_pct:+.6f}%','11/16正確率':f'{n.accuracy_pct:.0f}%','11/16猜UP':int(n.predicted_up_pct/2)})
    pd.DataFrame(rows).to_csv(OUT/'comparison.csv',index=False)
    monday=[]
    for stage,label in [('validation','9–10月'),('test','11/2–13'),('nov16','11/16')]:
        for r in weekdays[stage].query('weekday == 0').itertuples():monday.append({'期間':label,'策略':NAMES[r.strategy],'週一日期數':r.dates,'平均AR':f'{r.mean_AR_pct:+.6f}%','準確率':f'{r.accuracy_pct:.2f}%'})
    profiles=[]
    for stage,label in [('validation','9–10月'),('test','11/2–13'),('nov16','11/16')]:
        x=pd.read_csv(OUT/stage/'actual_weekday_profile.csv');x=x[x.period.eq('current_stage')]
        for r in x.itertuples():profiles.append({'期間':label,'星期':['一','二','三','四','五'][r.weekday],'日期數':r.dates,'市場平均盤中報酬':f'{r.mean_market_return_pct:+.6f}%','平均上漲股比例':f'{r.mean_stock_up_pct:.2f}%'})
    pd.DataFrame(profiles).to_csv(OUT/'weekday_market_comparison.csv',index=False)
    olddir=ROOT/'results/E7.5/2026-11-16_replay';old=pd.read_csv(olddir/'summary.csv').set_index('strategy');oldrows=[]
    oldp=pd.read_csv(ROOT/'data/live/E7.5/2026-11-16_replay/public_scored_predictions.csv',dtype={'stock_id':str})
    for name,label in OLDNAMES.items():
        r=old.loc[name];x=oldp[oldp.strategy.eq(name)];np.testing.assert_allclose(r.mean_AR_pct,100*np.where(x.pred==1,x.realized_return,-x.realized_return).mean(),atol=1e-12)
        hit=x[x.stock_id.isin(['1216','2615'])].set_index('stock_id').pred
        oldrows.append({'策略':label,'UP數':round(r.predicted_up_pct/2),'正確率':f'{r.accuracy_pct:.0f}%','AR':f'{r.mean_AR_pct:+.6f}%','統一':int(hit['1216']),'萬海':int(hit['2615'])})
    oldaudit=json.loads((olddir/'audit.json').read_text())
    for p,h in oldaudit['source_sha256'].items():assert sha(ROOT/p)==h,p
    assert oldaudit['prediction_sha256']==sha(ROOT/'data/live/E7.5/2026-11-16_replay/unscored_predictions.csv')
    pairv=pd.read_csv(OUT/'validation/paired_comparison.csv');pairt=pd.read_csv(OUT/'test/paired_comparison.csv')
    pairrows=[]
    for stage,label,df in [('validation','9–10月',pairv),('test','11/2–13',pairt)]:
        for r in df.itertuples():pairrows.append({'期間':label,'對原D的比較':NAMES[r.strategy],'平均差pp':f'{r.mean_delta_pp:+.6f}','探索性95%區間':f'[{r.ci95_low_pp:+.6f}, {r.ci95_high_pp:+.6f}]','勝/負/平':f'{r.win_days}/{r.lose_days}/{r.tie_days}'})
    report=f'''# E7.6 — 星期、資料間隔與星期一交互特徵

2026-11-16。已完成CPU實驗，沒有新聞或GPU。先前新方法11/16事後回放也一併完成，見下方與獨立報告。

## 固定設定及切分

目前採用的原D為70特徵Ridge，lambda=1、昨日組rho=.1、夜盤／其他rho=1，90日尺度平方時間衰減。本輪只比較三組，不改其他超參數：

- 原D70欄。
- D_calendar76欄：增加星期一至四四個one-hot（星期五為參考類別）、距上一個可用有效市場資料日的日曆天數、該間隔是否>=3。
- D_calendar_monday80欄：再增加星期一×夜盤開收報酬、星期一×夜盤相對前日盤收盤報酬、星期一×前日市場報酬、星期一×前日市場上漲比例四項。新特徵懲罰皆為1。沒有把星期數字1～5當線性大小，也沒有強制星期一偏空。

間隔欄位是**資料觀測間隔**，不是經官方交易日曆核准的休市長度，可能包含缺資料。星期與間隔在預測前可知；市場／個股交互項只用盤前已知值，沒有今天開收盤。每日期先預測再更新訓練資料。

使用者切分：初始train截至8/31；9～10月39個有效日validation；11/2～13共10個已開封test日期；11/16另列已開封公開價事後回放。**本輪星期特徵的想法是在看到11/16週一結果後提出，研究設計已受它影響，不能稱11月為未見測試。** 今日公開開收價格只用評分，未加入訓練或選模。

以39日平均Signed AR選三組中的最佳，包含不改的原D；同分偏好簡單者。不以星期一子集或11月排名選參數。選擇為 **{NAMES[chosen]}**，鎖定selection.json後分開執行test／nov16。

## 全期結果

{table(pd.DataFrame(rows))}

★為validation選定；11/16公開未調整價仍屬暫算，教師有效調整價未用於此評分。今天所有新模型都是收盤後回放，不是早上曾提交的策略；原D盤前CSV雜湊保持不變。

## 結果解讀

Validation選中的星期一交互版，在11/2～13平均AR降至+0.192503%，低於原D的+0.316515%；11/6單日相對原D差−3.731152 pp。星期一交互特徵即使在其他星期為零，重新聯合擬合也會改變截距與其他係數，不能把它當作只改週一的獨立開關。

簡單日曆版在11/2～13為+0.472866%，但它不是validation預先選出的第一名；只能列為後續候選，不能依這段已開封test重選並宣稱獨立驗證成功。其10日相對原D勝3／負3／平4，11/12貢獻+1.057010 pp，約占全期淨改善+1.563513 pp的68%。不把正的探索性短樣本區間當作已證實穩定改善。

Validation的6個星期一原D+0.233268%，日曆版+0.218871%，交互版+0.215856%，兩種擴充均較低。整體validation微幅進步不是「更擅長星期一」的證據。本輪保留原D，日曆版可固定設定後再累積真正未見日期；不再拿11/16改參數。

## 星期一子集

{table(pd.DataFrame(monday))}

日期數才是有效星期一樣本單位，不能把同日50股當成50個獨立星期一。Validation週一只有6日，舊test只有2日；11/16是另1日。這些數量不足以由單日結果宣稱穩定星期效應。

## 各星期的實際行情（描述性）

{table(pd.DataFrame(profiles))}

市場報酬為課程50股等權盤中報酬，不是加權指數日漲跌幅；上漲股比例以收盤>開盤計。11月先前兩個星期一（11/2、11/9）市場報酬皆正，不能從11/16大跌反推「星期一通常會跌」。初始train的各星期描述也保存在validation/actual_weekday_profile.csv，未據此另增網格。

## 相對原D差額

{table(pd.DataFrame(pairrows))}

5日期區塊bootstrap、3000次，區間僅供探索性解讀，未校正這次及先前反覆選模。星期一樣本少，沒有把股票列當獨立樣本另做顯著性宣稱。當前使用原D的決定不因今天單日回放排名而更改。

## 之前新方法若今天使用

{table(pd.DataFrame(oldrows))}

統一／萬海欄1表示猜漲、0表示猜不漲。兩支實際上漲股均被分層Ridge猜中，但該模型同時猜30股上漲，在全日只有2股真正上漲的環境下，整體仍遠低於原D。分層Huber猜27股上漲。E7.4夜盤rho=.1雖抓到統一，整體也沒有更好。

分層Ridge的預測市場均值約+0.014659%，而實際50股公開盤中均值−4.577154%，純市場策略因此全猜漲。原D是唯一早上已留存的預測；其他皆事後反事實比較，不據此重選今天本來要交的策略。

## 稽核與產物

共39×3＋10×3＋1×3＝150次日曆模型擬合。每階段首日與獨立sklearn解一致，特徵前綴／當日答案擾動不變、訓練日期<t、每天50支唯一股票、原D所有49個歷史日及11/16連續分數與二元預測重現、獨立重算AR、來源與逐日預測雜湊核對通過。

快照沿用1112歷史只追加1113的新日期；11/16夜盤使用02:00預測時已保存的檔案，不抓取今天新資訊補模型。合成11/16股票列僅供lag形成，當日真實值未輸入模型。歷史發布／修訂稽核限制仍沿用原D。

```bash
.venv/bin/python scripts/replay_e7_5_nov16.py
.venv/bin/python experiments/e7_6_calendar.py --stage validation
.venv/bin/python experiments/e7_6_calendar.py --stage test
.venv/bin/python experiments/e7_6_calendar.py --stage nov16
.venv/bin/python scripts/report_e7_6.py
```

Git彙總在`results/E7.6/`及`results/E7.5/2026-11-16_replay/`；詳細逐股預測在gitignored `data/live/E7.6/`及`data/live/E7.5/2026-11-16_replay/`。無平台提交、無新未來預測，未覆寫02:00原D檔案。
'''
    (ROOT/'docs/E7_6_CALENDAR.md').write_text(report)
    oldreport=f'''# E7.5與E7.4 — 11/16事後回放

2026-11-16收盤後，使用截至11/13教師資料與當天盤前已保存夜盤，固定先前模型設定重建預測。**今日結果先前已看過，所有新方法皆事後回放，不能聲稱曾在盤前提交。** 未變更原D預測。

{table(pd.DataFrame(oldrows))}

原D84%、+4.149203%；分層Ridge44%、+0.868487%，Huber46%、+1.302828%，夜盤rho=.1為78%、+3.782731%。之前新方法沒有勝過原D；AlwaysDown仍為96%、+4.577154%。抓到少數上漲股不代表總AR比較好。

原D全部連續分數及二元預測與02:00檔案重現。分層模型維持完整50股日期訓練規則，82,000股票日；原D與E7.4夜盤版本83,274股票日。另保留匹配D控制；它們當天二元預測恰與原D一致，但不混稱訓練資料完全相同。

公開未調整價格暫算，教師調整價仍待核對。詳細方法／星期實驗見[E7.6](E7_6_CALENDAR.md)，來源與原預測見[公開評分](E7_2_NOV16_PUBLIC_SCORE.md)。Git彙總`results/E7.5/2026-11-16_replay/`，私有逐股對照`data/live/E7.5/2026-11-16_replay/public_scored_predictions.csv`。
'''
    (ROOT/'docs/E7_5_NOV16_REPLAY.md').write_text(oldreport)
    dump=dict(calendar=checks,old_replay_source_hashes=True,old_replay_prediction_hash=True,selection_hash=sha(OUT/'selection.json'))
    (OUT/'verification.json').write_text(json.dumps(dump,indent=2)+'\n')
    print('SELECTED',chosen);print(table(pd.DataFrame(rows)));print(table(pd.DataFrame(monday)))
if __name__=='__main__':main()
