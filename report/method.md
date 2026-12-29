# E7.7 實驗細節與重現方式

[回到撰稿指南](README.md) · [一頁版](team_summary.pdf) · [跨階段數據](team_metrics.csv)

## 一個交易日怎麼走完

以 2026/09/01 為例。Phase 1 的前 64 天已各自預測、計分，分數保留。8/31 收盤後，該日的還原開收盤價可用來計算已知報酬，9/1 重訓即可納入這筆樣本。9/1 的 **輸入**也可以用 8/31 的價量。9/1 的**答案**只在產生當日預測後評分，下一次重訓才納入。兩天都各算一次驗證分數。

- **樣本**　每列為一股一天，取課程 `Top50@Y` 的固定 50 股。自 2020 年起使用有效歷史。還原開盤或收盤非正、非有限值的資料在計算滯後特徵前剔除，例如 10/23 的占位值。歷史期不足 50 股的日期不評分，其餘有效樣本仍可進入後續訓練。
- **計分**　實際報酬以百分比表示，`r = 100 × (還原收盤 / 還原開盤 − 1)`。預測值大於零填 1、其餘填 0，得分依序為 r、−r。平盤方向標籤為 0，無論預測什麼都得零分。當日 AR 為 50 筆的平均計分報酬。正確率分母是股票日數，正分天數只計 AR 嚴格大於零的日期。
- **切分**　[驗證程式的 evaluate 與 report](../scripts/validate_e7_7_grid.py) 分別計算日分數與期間排名。每個設定固定跑完 84 天，每天重新估計模型係數。Phase 1 結束後，10 月至 11 月競賽開始前的有效資料也可加入後續訓練，這段不列入 84 天或 29 天分數。
- **回放**　[session_frames](../scripts/replay_e7_7_competition.py) 先切掉當日台股答案、當日期貨日盤與不可用的全球欄位，生成輸入。[run](../scripts/replay_e7_7_grid.py) 取得預測後再讀當日答案。已留存 11/18、11/25、11/30、12/01 四天的原版 D 盤前檔，可核對 200 筆方向；其餘日期有事後快照。11/18 才採用的美股對齊規則也套回較早日期。歷史檔無法逐日證明最早發布時間或排除後續修訂。

## 70 項特徵如何組成

下表順序與模型矩陣一致。C 採第 1～63 欄，D 再加入第 64～70 欄。台股個股滯後以該股先前有效交易紀錄計算。產業依[固定公司分類](../docs/TOP50_COMPANIES_TAIEX.md)與 [sector_map](../experiments/e6_0_daily_online.py) 決定，計算同業平均時排除自己。

| 欄位 | 數量 | 定義與來源 |
|---|---:|---|
| 1～10 | 10 | 前一有效日盤中報酬、上漲與平盤旗標、絕對報酬、報酬除以 20 日標準差、隔夜報酬、收盤位置、上下影線、振幅 |
| 11～20 | 10 | 前 2、3 日盤中報酬，帶正負號的連續漲跌天數，3、5 日均報酬，市場及同業各自的平均報酬與上漲率，個股減同業報酬 |
| 21～29 | 9 | 外資與投信淨買賣股數占成交量、外資持股比率變化及水準、20 日相對量及收盤報酬波動、3 與 5 日收盤動能、同業外資淨買賣占比 |
| 30～35 | 6 | 成交量變化、成交金額與筆數各自的 20 日相對值及變化率、每筆金額相對 20 日均值 |
| 36～46 | 11 | 外資、投信淨買賣占比的 3、5 日均值，自營商自行買賣和避險各自的當期占比與 3、5 日均值，外資持股比率 5 日變化 |
| 47～56 | 10 | 相對強弱指標及變化、移動平均變化率、以均線縮放的 MACD 和平均真實波幅、布林通道上下軌相對中軌差及中軌變化率、10 與 20 日收盤動能 |
| 57～63 | 7 | NASDAQ、S&P 500、VIX、台股加權指數、韓國綜合指數及台指期未平倉量的變化率，另加 VIX 水準 |
| 64～70 | 7 | 台指期夜盤開收報酬、相對同合約上一次日盤收盤報酬、振幅、收盤位置、相對量、絕對報酬、缺值旗標 |

- [個股與同業](../experiments/e6_0_daily_online.py) 和 [features 的欄位順序](../experiments/e7_1_grouped_ridge.py) 決定前 63 欄。淨買賣股數除以成交量後限制在 ±5。收盤位置為（收盤 − 最低）除以（最高 − 最低），分母為零則留缺值。
- [美股對齊](../scripts/predict_nov18_D_us2_aligned.py) 僅讓 NASDAQ 和 S&P 500 使用課程當日列中已結束的美股收盤，其餘全球欄位只取日期嚴格較早的有效值。見 [11/18 核對紀錄](../docs/E7_7_US2_ALIGNMENT_NOV18.md)。
- [夜盤資料](../experiments/e7_2_public_futures.py) 取交易歸屬日有效且有成交的最近月 TX 盤後合約。相對量用之前 20 次夜盤均量，至少 5 次。05:00 是結束時間上界，不能視為檔案發布時間。驗證與回放程式遇到計分日夜盤欄位缺漏會停止。

## 估計與選模

每一日僅用訓練列估計中位數（整欄缺值時補 0）、加權平均和加權母體標準差（不大於 10⁻¹⁰ 時設為 1）。標準化後截在 ±10，再扣除截斷後的加權訓練均值。預測列共用相同轉換。權重隨日曆天數 d 變化，`w = (1 + d / 90)⁻²`。90 天前的相對權重為 1/4，保留更早資料。

[grid_scores](../scripts/validate_e7_7_grid.py) 以加權平均平方誤差加上係數平方懲罰為目標。截距不受罰，前 20 欄懲罰係數為 λρ，其他欄為 λ。例如入選 D 的兩組係數分別為 0.02 與 2。完整公式見[一頁版](team_summary.pdf)。若用 scikit-learn Ridge 重現，先將前 20 欄除以 √ρ，傳入樣本權重並設定 `alpha = λ × sum(w)`。程式的 `check_scores` 以這個方式獨立抽驗。

| 參數 | 搜尋範圍 |
|---|---|
| 特徵版本 | C、D |
| λ | 0.001、0.01、0.1、0.5、1、2、5、10、50、100 |
| ρ | 0.01、0.05、0.1、0.25、0.5、1、2、4、10 |

共 180 組。以未四捨五入的 Phase 1 日均 AR 遞減排序，同分以模型、λ、ρ 遞增排列。先看[驗證表](../results/E7.7/validation/validation.csv)，再按模型、λ、ρ 對應到[回放表](../results/E7.7/grid29/ranking.csv)。`rank_84` 是驗證名次，`rank` 是回放名次，兩者均限這 180 組。研究者已看過兩段成績，這次比較只能說明若依這條規則選模會得到什麼結果。

## 比較、限制與計算成本

- **穩定性**　[比較表](team_metrics.csv) 中 `daily_sd_pct` 是日分數樣本標準差，分母為天數減一。全填 0 是同日期基準。`vs_zero_mean_pp` 是日均差，單位為百分點。`competition_total_pct` 只對 Phase 2 求和，Phase 1 留空。依樣本數直接比較兩段總分會誤導。
- **夜盤對照**　固定（2，0.01）只改有無夜盤並重訓。D 相對 C 在驗證期 45 勝 28 負 11 平，回放 10 勝 12 負 7 平（日分差絕對值 ≤ 10⁻¹⁰ 視為平）。若比較全部 90 個參數配對，D 在兩期分別贏 67、34 對。這些配對共用交易日，無法當成獨立重複試驗。
- **可解釋性**　單股預測可拆成截距加上各組標準化特徵乘係數之和。夜盤七欄當天對 50 股相同，但加入後會重估全部係數。兩個版本的預測差同時包含夜盤直接貢獻和重訓造成的其他係數變化。[11/25 案例](../results/E7.7/competition/README.md) 使用原版參數。
- **效率與擴充性**　對 n 筆、p 欄，密集加權矩陣的建立約為 O(np²)，求解約為 O(p³)，特徵矩陣儲存為 O(np)。同日 180 組共用矩陣。固定 p 時，增加股票或歷史長度主要提高建構矩陣的成本。線性加總便於拆解，但交互作用須另外設計。
- **計時**　[benchmark](../scripts/export_e7_7_report.py) 使用 11/25 原版 D，83,624 列、70 欄、50 股預測，Intel Core i9-13900H，數值函式庫限制 2 執行緒。先暖機一次，再取 10 次中位數，首次 235.11 毫秒，第二次 259.28 毫秒。包含權重、補值、標準化、求解與預測，排除讀檔、特徵建構、下載與提交。此為原版單設定計時，無法代表整套盤前流程。

## 檔案與重跑

閱讀或匯入表格只需 Git 內的檔案。完整重跑另需本機課程行情與期貨快照，原始資料、逐股預測及憑證未上傳。先核對[驗證檔案清單](../results/E7.7/validation/inputs.sha256)和[回放包內容](../results/E7.7/grid29/README.md)。下面的路徑是範例，在 repo 根目錄執行。

```powershell
python -m pip install -r requirements.txt
$Data = "$HOME/Downloads/html_fp/data"
$Bundle = "../html_fp_local_20261227.zip"
python -X utf8 scripts/validate_e7_7_grid.py --data $Data --out results/E7.7/validation
python -X utf8 scripts/plot_e7_7_grid.py
python -X utf8 scripts/replay_e7_7_grid.py --data $Data --bundle $Bundle
python -X utf8 scripts/report_e7_7_grid.py --out results/E7.7/grid29
python -X utf8 scripts/export_e7_7_report.py --data $Data --bundle $Bundle
```

最後一行讀取前面兩次評分的本機逐日檔與[輸入雜湊](../results/E7.7/grid29/inputs.json)，核對入選參數和基準，輸出 `data/live/E7.7_grid_replay/team_metrics.csv`。與 [report/team_metrics.csv](team_metrics.csv) 比對。圖表與 CSV 的輸出路徑見[驗證說明](../results/E7.7/validation/README.md)及[競賽回放說明](../results/E7.7/grid29/README.md)。

## 引用與實驗環境

- 嶺迴歸採用 Hoerl, A. E. & Kennard, R. W. (1970). Ridge Regression: Biased Estimation for Nonorthogonal Problems. *Technometrics*, 12(1), 55–67。時間權重與分組懲罰為本實驗設定。
- 數據來源為課程提供的台股與全球行情、[臺灣期貨交易所 TX 每日行情](https://www.taifex.com.tw/cht/3/futDailyMarketView)及 FinMind 的 TX 快照。回放包中的檔名為 `FinMind_TX_20261113_20261224.json`。計分及報告規則見 NTU Machine Learning, Fall 2026, Final Project，第 2～4 頁。
- [依賴清單](../requirements.txt)。本次使用 Python 3.12.6、NumPy 2.5.5、pandas 2.3.3、SciPy 1.18.1、scikit-learn 1.10.0、threadpoolctl 3.8.0、Matplotlib 3.11.2。矩陣求解用 SciPy，抽驗用 scikit-learn。套件引用可參考 Pedregosa et al. (2011), *Scikit-learn: Machine Learning in Python*, JMLR 12, 2825–2830。
