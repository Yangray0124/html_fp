# Financial Prediction — NTU ML 2026

透過歷史台股、美股與技術指標，預測指定 **50 支台股在某交易日的收盤價是否高於開盤價**。這個儲存庫記錄可重現的 ML 實驗、訓練曲線和研究日誌；目前僅包含離線回測，**還沒有建立 Phase 2 正式的每日自動提交流程**。

> **最新研究狀態（2026-11-11）：** 已完成 **E5.0 報酬幅度加權分類**。七段歷史 Walk-Forward 中，P99 限幅加權分類 AR **+0.0674%（5/7 段勝 Always Down）**，但仍低於 **E4.0 的 14 特徵 Huber-LightGBM +0.0785%（6/7 段）**；在**已開封**的 2026/06～09、84 天上，P99 分類 **−0.0256%**、E4.0 **+0.0751%**。**目前保留 E4.0 作主要基準，不以 84 天答案選模。** [查看 E5.0](#e50) · [公開資料與 09:00 可得性](docs/PUBLIC_DATA_SOURCES.md)。

## <a id="contents"></a>🧭 快速導覽

> **第一次閱讀：** 建議先看 [實驗總表](#experiment-index)，再看 [2026 歷史測試](#test-2026) 與 [研究方法](#roadmap)。需要換聊天室，直接開 [PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md)。

| 🔬 **實驗與比較** | 📈 **最新研究** | 📚 **資料與操作** |
|:---|:---|:---|
| [全部實驗總表](#experiment-index) | **[E5.0 加權分類最新實驗](#e50)** | [50 家 × NASDAQ／S&P 500](#top50) |
| [2026 測試集比較](#test-2026) | [E2.1 Global-only](#e21) | [新聊天室銜接](#handoff) |
| [E0.1 昨天方向](#e01) | [E2.0 Random Forest](#e20) | [專案檔案架構](#structure) |
| [E1.0–E1.6 Logistic](#model-summary) | **[E1.6 三態策略（含觀望）](#e16)** | [如何重跑](#run) |
| [研究計畫](#roadmap) | **[E5.0 報酬加權分類](#e50)** | [完整實驗日記](#diary) |
| [公開資料研究計畫](docs/PUBLIC_DATA_SOURCES.md) · [金融競賽方法研究（2026）](docs/FINANCIAL_ML_COMPETITIONS_METHODS_2026.md) | [E1.1 訓練曲線](#e11) | [老師 PDF／資料規格](docs/COURSE_SOURCE_GUIDE.md) |

---

<a id="experiment-index"></a>
## 實驗總表

> 這裡只放每次實驗的 **方法與主要結論**；參數、所有數值與研究理由留在各實驗資料夾和最下面的日記。**2025 H2 與 2026 Jun–Aug 是不同測試期間，不能把兩者分數直接排名。**

| 實驗 ID | 方法／更動 | 重點結果（註明測試期間） | 狀態 |
|---|---|---|---|
| **E0.0** | 永遠預測下跌（無訓練對照） | 2025 H2 AR +0.0715%；2026 Jun–Aug AR −0.0548% | 已完成 |
| **E0.1** | 跟昨天方向；另測昨天漲才買、否則現金 | **2026 Jun–Aug Signed AR +0.1411%**；只買策略模擬累積 +6.32% | 已完成 |
| **E0.2** | 去年同月同日方向；休市就找去年之前最近一個交易日 | 2026 Jun–Aug AR −0.0282%；只買／不交易模擬累積 +0.74% | 已完成 |
| **E0.3** | 三個月前同月日方向；休市回溯至更早交易日 | **2026 Jun–Aug AR −0.0020%；只買／不交易每筆平均 +0.0264%** | **本次新增** |
| **E0.4** | **亂數預測對照：每支獨立 vs 每天 50 支同方向**；各模擬 10 萬次 | 2026/06～08 64 日：隨機 AR 均值約 0%；獨立亂猜超過 E0.1 的機率 **0.309%**，每天同向亂猜則 **17.97%** | **最新完成（隨機對照）** |
| **E1.0** | 原始 11 Features + Logistic Regression | 2025 H2 AR +0.0647% | 已完成 |
| **E1.1** | Mini-batch Gradient Descent + Early Stopping | 2025 H2 AR +0.0680%；最佳 Epoch 13 | 已完成 |
| **E1.2** | 11 Features → 77 個二次多項式項 | 2025 H2 AR +0.0630%；未改善 | 已完成 |
| **E1.3** | 一次項 vs sin/cos vs 一次項＋sin/cos | 2025 H2 AR +0.0647%／+0.0687%／+0.0603% | 已完成 |
| **E1.4** | 精簡 2／4 個盤前特徵；針對性二次 Logistic；檢驗倒 U 型 | 七段 WF：Global2 Linear CE 0.686829；完整二次 14 項較差 | 已完成 |
| **E1.5** | 同樣 2／4 個特徵，測一次～五次完整多項式 Logistic | 七段 WF：Global2 四次 AR +0.0739%，但只有 2/7 段勝 Always Down；最低 CE 仍是一次 | 已完成 |
| **E1.6** | **增加不買不賣（Flat）**：一次／四次 Logistic 的信心觀望帶、極端美股行情篩選 | 四次 ±0.04：平均模擬報酬 +0.0586%，交易 84.5%，事後觀察 6/7；**時間順序選門檻僅 2/7** | **最新完成（探索性）** |
| **E2.0** | Random Forest，80 棵樹；7 段 Walk-Forward 選設定 | 2026 Jun–Aug AR −0.0535%，接近 Always Down | 已完成 |
| **E2.1** | 只用原本 3 個 Global Features（RF／Logistic），與原始 11 個特徵比較 | RF Global-only Test AR −0.0548%；Logistic Global-only Test AR −0.0548% | 已完成 |
| **E3.0** | 使用原 ZIP 前日法人／持股與 TX_OI，測試 Logistic、Spline 與淺層 Boosted Trees | 七段歷史 Val：Spline＋法人 CE 0.686654，AR +0.0625%，4/7 勝 Always Down | 已完成（歷史驗證） |
| **E3.2** | **E1.4～E3.0 全模型用相同 2026/06～08 已開封 64 日評估**，Train 到 2026/05 | E1.5 四特徵四次 **+0.0319%**、E3.0 Spline＋法人 **+0.0286%**；E0.1 昨天方向 **+0.1411%**；6/8 的影響很大 | **最新完成，非全 84 日官方分數** |
| **E4.0** | **將分類改成預測盤中報酬率**：Ridge、Huber、Spline Ridge、LightGBM／Huber-LightGBM、HGBR；含 2／9／14 特徵消融 | 七段歷史 WF：**Huber-LightGBM 14 特徵 AR +0.0785%、6/7 勝 Always Down**；95% Bootstrap CI 相對 Down **[−0.0023,+0.0792] 個百分點** | **最新完成（非獨立測試）** |
| **E4.1** | **前三個交易日動能能否補救 E4.0 漏掉的大漲股？** 測 3 日簡單方向規則及固定參數的 E4.0 + 5 項近期特徵 | 七段 WF：14 特徵 AR **+0.0785%（6/7）**；19 特徵 **+0.0711%（3/7）**，沒有改善；11/10 反映盤中方向與隔夜 gap 不同 | **最新完成，探索性** |
| **E5.0** | 在原 E4.0 14 特徵上改成依 `|報酬率|` 加權的 LightGBM Binary BCE；比較原始權重、P95／P99 限幅、平方根及一般 BCE | 七段 WF：加權 P99 **+0.0674%（5/7）**，普通 BCE +0.0392%，**原 Huber +0.0785%（6/7）**；已開封 84 日 P99 **−0.0256%**、原 Huber **+0.0751%** | **已完成，未勝過 E4.0** |

<a id="e04"></a>
## E0.4 — 隨機預測真的比我們差嗎？

為了跟所有已測策略公平比較，固定在**同樣已開封 2026/06/01～08/31 的 64 天、50 家、3,200 股票日**。這不是完整官方 Phase 1 **84 天**。對隨機預測並不訓練模型，兩種機制各以固定 Seed 模擬 **100,000 次**：

- **每支股票獨立亂猜：** 3,200 個股票日都各自以 50% 機率猜上漲／下跌。
- **每天全體同向亂猜：** 每個交易日只猜一個上漲／下跌方向，當天 50 家都沿用；共 64 次方向選擇，更接近原先只用 Global Feature 的全市場方向模型。

| 對照 | 模擬平均 AR | 模擬 AR 標準差 | 中間 95% 模擬 AR 範圍 | 達到／超過 E0.1 AR +0.1411% 的比例 |
|---|---:|---:|---:|---:|
| **股票日獨立隨機** | 約 0% | 0.0516% | **−0.1014%～+0.1006%** | **0.309%** |
| **每日全 50 家同向隨機** | 約 0% | 0.1531% | **−0.2979%～+0.2992%** | **17.971%** |
| Always Down（固定） | **−0.0548%** | — | — | — |
| **E0.1 跟昨天（固定）** | **+0.1411%** | — | — | — |

兩種隨機猜法平均 Accuracy 都約 **50%**；Always Down 的 Accuracy **52.656%**、E0.1 的 Accuracy **52.375%**。這顯示**AR 不等於 Accuracy**：猜對較大漲跌的方向，可能比單純猜對較多次更重要。

![隨機兩種方式的 AR 分布（使用 Monte Carlo 均值與標準差的常態近似曲線）](results/E0.4/random_ar_distributions.svg)

同日的 50 支台股高度受到共同市場事件影響。每日猜同一方向時，隨機 AR 標準差是每股日獨立亂猜的約 **2.96 倍**，**方差約 8.8 倍**；所以一次亂猜得到不錯 AR 並不稀奇，尤其是同日一起猜。這不能證明 E0.1 沒訊號，卻說明不能把 3,200 股日當 3,200 個獨立市場事件。

**注意：** 這些 95% 區間是「固定 64 天真實報酬、換隨機硬幣」的 Monte Carlo 分布，**不是模型未來泛化能力的信賴區間**。我們已多次觀察這 64 天，隨機對照也不是替 E0.1 提供事後無偏的顯著性證據。

[完整說明](docs/E0_4_RANDOM_BASELINES.md) · [可重跑程式](experiments/e0_4_random_prediction.py) · [10 萬次模擬彙總](results/E0.4/random_summary.csv)

<a id="e03"></a>
## E0.3 — 三個月前漲，今天也買？

規則與 E0.2 同樣簡單，**完全不訓練**。對今天日期 `t` 先減去 **3 個日曆月**，找該股票在那一天的 `y`；若休市，改取目標日期之前最近的該股交易日。這跟「往前數 60 個交易日」是**不同**定義。本實驗沒有看測試結果再修改規則。

| 2026/06～08、3,200 筆 | 正確率 | 競賽 Signed AR | 只買不放空：平均每筆股票日報酬（沒買記 0） |
|---|---:|---:|---:|
| E0.1 昨天方向 | **52.38%** | **+0.1411%** | **+0.0980%** |
| **E0.3 三個月前方向** | 49.63% | **−0.0020%** | +0.0264% |
| Always Down | 52.66% | −0.0548% | 不適用 |

![E0.3 三個月前與昨天方向的示意累積資產](results/E0.3/equity_opened_test_2026_06_08.svg)

2020 年 4 月～2025 年 12 月、約 **70,074 筆**有效比較中，三個月前方向的 Signed AR 為 **+0.0116%**，昨天方向在相同樣本只有 **−0.0167%**；但此結果仍弱於 Always Down **+0.0273%**。時間區間不同、強度不穩定，因此不能視為「三個月一定重複」的季節規律。

[程式](experiments/e0_3_follow_three_months.py) · [歷年與測試期完整彙總](results/E0.3/period_metrics.csv) · [定義](results/E0.3/config.json)

<a id="e21"></a>
## E2.1 — 只用 Global Features 會不會更好？

這裡所稱 Global-only，是指**原本 11 個特徵裡面的 3 項**：`prev_nasdaq_return`（Nasdaq 昨日報酬）、`prev_sp500_return`（S&P 500 昨日報酬）、`prev_vix`（VIX 昨日數值，**不是 VIX 變化率**）。並**沒有**把 Global CSV 的 `^TWII`、`^KS11`、`TX_OI` 新增進來。

直接拿 **E2.0 的 RF-small（80 棵樹、depth 4、葉節點至少 200 筆）** 固定設定，和相同設定的 11-Feature Forest 比較；也額外測固定 `C=1` 的 Logistic Regression。**沒有在 2026 已開封 Test 上挑參數或門檻**；比較沿用七段 Walk-Forward。

| 模型 | 七段平均 Validation CE ↓ | 2026/06～08 Test CE ↓ | Test AR | Test UP 比例 |
|---|---:|---:|---:|---:|
| **RF：11 Features** | **0.687360** | 0.695717 | −0.0535% | 0.25% |
| **RF：Global 3** | 0.687760 | **0.694963** | −0.0548% | 0% |
| Logistic：11 Features | 0.687586 | 0.696809 | −0.0589% | 1.34% |
| **Logistic：Global 3** | **0.687061** | **0.693579** | −0.0548% | 0% |

![只用 Global vs 11 features 的七段 Walk-Forward AR](results/E2.1/walk_forward_comparison.svg)

**解讀：** 三個 Global Features 在 Logistic 的平均歷史 Validation CE 反而更低，在這次已開封 Test 也是較低；但兩個 Global-only 模型都 **3200/3200 預測下跌**，其 Signed AR 自然等於 Always Down。改善機率預測，不代表超過 0.5 的方向分類會改變，更不保證 AR 變高。

**Global 資訊時間對齊（2026-11-10 重新核對）：** E1.x 的 `load_features` 先按台灣日期合併 Global CSV，再將 Nasdaq／S&P／VIX 欄位 `shift(1)`。但我們已用真實歷史價格核實：Global 的美股欄位至少在 2020/01/03、01/06 已經記錄**前一個美股交易日的收盤**，所以舊版 E2.1 可能額外多 Lag 一個台股交易日，不能據此否定原本應可於 09:00 前取得的美股訊號。舊結果不更動；後續需先修正並驗證全期間的資料發布時間，再另開新實驗。詳見 [Global 相關性與時間對齊](docs/TOP50_GLOBAL_INDICES.md)。

[程式](experiments/e2_1_global_only_ablation.py) · [Walk-Forward 比較](results/E2.1/walk_forward_summary.csv) · [測試數值](results/E2.1/split_metrics.csv)

<a id="top50"></a>
## 指定 50 家公司 vs NASDAQ、S&P 500、VIX（優先閱讀）

**本節是與使用者確認後修正的重點：我們要看的是 50 家台股與美國／全球市場的關係，而不是只看台灣加權指數。** 資料期間 **2020～2025**，使用課程 `^IXIC`（NASDAQ Composite）、`^GSPC`（S&P 500）、`^VIX`。對每支股票計算**與上一晚美股資料的 Pearson 相關係數**，並且嚴格區分台股昨收到今開、昨收到今收、今開到今收三種不同的報酬。

| 50 家的歷史 r 中位數 | NASDAQ Composite | S&P 500 |
|---|---:|---:|
| **台股隔夜（昨收→今開）** | **+0.414** | **+0.411** |
| 台股收盤到收盤（昨收→今收） | +0.216 | +0.203 |
| **台股盤中（今開→今收；本競賽預測目標）** | **−0.040** | **−0.044** |

重要的金融直覺是：**前一晚美股的資訊，很多可能先反映在台股隔天的開盤跳空，之後的盤中報酬未必跟著美股方向繼續變動。** 50 家的 `ΔVIX` 與台股盤中 r 中位數約 **+0.046**。此外 NASDAQ 與 S&P 500 在此 Global CSV 中的日報酬 r 約 **+0.949**，屬於高度相關、訊號重疊的兩種特徵，並非獨立資訊。

![50 家台股與美股指標的隔夜／盤中相關性](results/Top50/top50_us_global_heatmap.svg)

**<a href="docs/TOP50_GLOBAL_INDICES.md">完整 50 家公司 × NASDAQ／S&P 500／VIX 指標表、時差解釋與逐股數值</a>** · [完整數值 CSV](results/Top50/top50_us_global_correlations_2020_2025.csv) · [可重算分析程式](scripts/analyze_top50_global_indices.py)

### 必看：Global 資料可能已經對齊台灣的可得日期

對照歷史收盤價確認：老師 ZIP 的 `global_data.csv` 中 `2020-01-03` 的 NASDAQ=**9092.19**、S&P 500=**3257.85**，**對應美股 2020-01-02 收盤**；`2020-01-06` 的 NASDAQ=**9020.77**、S&P 500=**3234.85**，對應美股 2020-01-03 收盤。這代表 **Global 的美股數值至少在這些日期已按隔天台灣日期對齊**。

**⚠️ E1.0～E2.1 的既有程式，是先以相同台灣日期合併 Global 後，仍多做了一次 `.shift(1)`。這可能讓原本已經是「前晚美股」的資料再多落後一個股票交易日。** 舊實驗結果保留，不可偷偷覆蓋或宣稱它們是修正後的結果；若要比較修正前後，必須另開新實驗，並先處理台美假日、Missing Values 與 09:00 真實可得時間。特別是 E2.1 Global-only 的結論，**不應視為對「真正前晚美股資訊」的最終評估**。

原先與台灣加權指數 `^TWII` 的分析仍保留：[舊版 50 家與 TAIEX 的完整公司表](docs/TOP50_COMPANIES_TAIEX.md) · [台股加權相關係數圖](results/Top50/top50_taiex_correlation.svg)。`^TWII`、`^KS11` 當日完整收盤資訊不能直接拿來做台北 09:00 前的預測；僅可做事後關聯分析。

<a id="test-2026"></a>
## 2026 年 6～8 月測試：跟昨天 vs 跟去年

**評估期間：2026-06-01～2026-08-31，指定 50 支股票 × 64 交易日 = 3,200 筆。** 2026/09 不在目前 ZIP 裡，所以這不是完整 84 日的 Phase 1 分數。

兩種規則完全不訓練：`E0.1: 預測今日 y = 昨日該股 y`；`E0.2: 預測今日 y = 去年同月同日該股 y`，若去年那天休市則回溯到當天以前最後一個交易日。兩種都使用同樣的 50 支股票、同樣的測試日期。

| 策略 | 2026 Jun–Aug 方向正確率 | Signed AR（長／短，競賽定義） | 只買不放空：平均每筆股票日報酬（未買記 0） | 示意複利資金終值（只買／不交易，起始 1） |
|---|---:|---:|---:|---:|
| **E0.1 跟昨天** | **52.38%** | **+0.1411%** | **+0.0980%** | **1.0632** |
| **E0.2 跟去年同日** | 48.72% | −0.0282% | +0.0133% | 1.0074 |
| Always Down | 52.66% | −0.0548% | 不適用 | 不適用 |
| Always Up | 47.34% | +0.0548% | 不適用 | 不適用 |

![E0.1 與 E0.2 在 2026/6–8 的示意累積資產](results/E0.2/test_equity_monthly_2026_06_08.svg)

圖片是**每日複利後，截取各月底的資產值**（不等於競賽平均 AR）。沒有考慮交易手續費、稅、滑價、放空限制等，因此不能當成實際獲利；「只買不放空」也不是正式競賽的 0／1 Signed AR 計分方式。

為什麼不能只看這段就認定「跟昨天」有規律？在 **2021～2025** 共 1,214 個交易日裡，跟昨天 Signed AR **−0.0099%**、跟去年同日 **+0.0248%**、Always Down **+0.0269%**；到了 2026 Jun–Aug，排名反轉。2026 的三個月中，跟去年同日僅 7 月 AR 為正，6 月與 8 月為負，跨市場期間穩定性不足。

**測試集狀態已變更：2026/06～08 現在正式被我們打開過。** E0.1、E0.2 規則在檢視這段結果前已固定，這次可視為一次歷史測試；但**往後不能再把同一段當作未觀察過的 Test，也不能根據這次結果反覆挑模型與調參**。

[重跑 E0.2](experiments/e0_2_follow_last_year.py) · [兩組規則的歷年與 2026 測試結果](results/E0.2/period_metrics.csv) · [設定與測試集狀態](results/E0.2/config.json)


<a id="e50"></a>
## E5.0 — 依照實際漲跌幅度加權的分類，有沒有比回歸好？（2026-11-11）

**已真實執行 42 個模型：6 組（一般 Binary Cross Entropy、`|r|`、P95 截斷、P99 截斷、`sqrt(|r|)` 加權分類，以及原 E4.0 Huber 回歸）× 七段 2023 H1～2026/05 Expanding Walk-Forward。** 完全沿用 E4.0 的 **14 特徵**及 120 棵樹、7 個葉節點、深度 3 等固定 LightGBM 樹參數。每 Fold 僅在訓練資料中以 `|當天真實盤中報酬|` 產生 Sample Weight，並標準化為訓練平均權重 1；**不將任何 Validation / 已開封 84 日報酬當成預測輸入或訓練權重**。

| 方法 | 七段等權平均 Signed AR | 勝 Always Down | Accuracy | UP 比例 |
|---|---:|---:|---:|---:|
| Always Down | +0.0425% | — | — | 0% |
| 一般 BCE LightGBM | +0.0392% | 3/7 | 55.38% | 5.60% |
| `|r|` 加權 BCE | +0.0612% | 5/7 | 51.57% | 47.50% |
| `|r|` Train P95 截斷 BCE | +0.0630% | 5/7 | 51.55% | 46.40% |
| **`|r|` Train P99 截斷 BCE** | **+0.0674%** | **5/7** | 51.65% | 47.73% |
| `sqrt(|r|)` 加權 BCE | +0.0654% | 5/7 | 52.08% | 43.59% |
| **原 E4.0 Huber 回歸** | **+0.0785%** | **6/7** | 53.18% | 32.98% |

**同一模型在完整 2026/06～09 84 天（4,200 筆）已開封歷史日期上的事後比較**：一般 BCE **+0.0333%**；原始 `|r|` 加權 **−0.0342%**；P95 **+0.0017%**；P99 **−0.0256%**；平方根加權 **+0.0304%**；E4.0 Huber **+0.0751%**；Always Down **−0.0204%**。所有模型均只訓練到 2026/05，**84 天不參與 Fit**，但已是我們研究中反覆看過的資料，因此**不是 pristine Test，也不能根據 84 日結果後驗挑模型**。加權 BCE 從平均 UP 5.6% 提高到約 47.7%，導致市場狀態敏感度改變，這可能解釋其 2026 表現較不穩定（只是假說，不是已證因果）。

以交易日為單位的五日區塊 Bootstrap：P99 加權 vs 普通 BCE 平均增益 **+0.0282 個百分點**、探索性 95% 區間 **[−0.0153,+0.0775]**；P99 加權 vs Huber 差距 **−0.0111 個百分點**、區間 **[−0.0409,+0.0174]**，**都包含零**，也未修正反覆比較多模型的選擇偏差。P99 在事後不計 2024/08/07、2025/04/08/11/15 的七段 AR 仍約 +0.0640%，但只有 4/7 段勝 Always Down；不能事後刪除不利日期。

**結論：** E5.0 驗證「讓分類重視漲跌幅度」有合理方向，但不應取代 E4.0 Huber-LightGBM。保留 E5.0 做研究對照，優先尋找真正未見日期，再嘗試 E5.1 市場＋個股分層回歸。

[完整分析與數學](docs/E5_0_RETURN_WEIGHTED_CLASSIFICATION.md) · [重現程式](experiments/e5_0_return_weighted_classification.py) · [七段平均結果](results/E5.0/summary.csv) · [各段 AR](results/E5.0/period_AR_percent.csv) · [84 日已開封對照](results/E5.0/opened_84day_descriptive_NOT_for_tuning.csv) · [探索性 Bootstrap](results/E5.0/bootstrap_selected.csv)

<a id="e41"></a>
## E4.1 — 前三個交易日能否幫 E4.0 預測？

11/10 大漲的 1303、2059、2603 在 11/5 盤中下跌後，11/6、11/9 多數反彈；但 11/10 大跌的 2207、2327、2454 同樣曾在前幾天盤中上漲。**11/10 真正上漲的 24 支中，18 支（75%）前三天至少兩天盤中漲；下跌／平盤的 26 支中，也有 18 支（69%）符合此條件**，所以無法單用「過去三天多數上漲」清楚分辨漲跌。

11/05、11/06、11/09 的盤中上漲股票分別為 **3／44／39 支（共 50 支）**；但比較 11/04 收盤到 11/09 收盤，**45/50 支累積仍下跌**，顯示**開盤跳空與盤中報酬是兩種不同訊號**。這也是 E4.0 已經分開使用前日盤中、隔夜報酬的原因。

七段 2023 H1～2026/05 歷史 Walk-Forward：過去三天多數盤中上漲就猜 UP，平均 Signed AR **+0.0032%**；前三天盤中報酬總和為正就猜 UP 是 **−0.0173%**；前三天收盤價累計下跌就猜 UP（反轉）是 **+0.0332%**，都不如 Always Down **+0.0425%**。

進一步真正重跑 Huber-LightGBM：**固定原 E4.0 所有訓練與樹模型參數**，在 14 特徵之外新增「t−2 盤中報酬、t−3 盤中報酬、前三天上漲次數、前三天盤中報酬合計、前三天 Close-to-close 累計動能」共 5 項。結果七段平均 AR **由 +0.0785% 降到 +0.0711%**，勝 Always Down 的段數 **由 6/7 降到 3/7**。因此**目前沒有理由為了 11/10 個別大漲股，就改用這些新特徵**；有可能和既有五日動能高度重複或引入雜訊，不能藉單次消融判定必然成因。

[詳見 E4.1 實驗說明](docs/E4_1_RECENT3.md) · [可重跑 E4.1 程式](experiments/e4_1_previous_3day_ablation.py) · [七段彙總](results/E4.1/summary.csv)。這是反覆觀察過的歷史開發期探索，不能當新的獨立 Test。

<a id="e40"></a>
## E4.0 — 先預測「開盤到收盤的報酬率」，再決定 UP／DOWN

這次根據老師 AR 的數學目標，正式將**要預測的值**從 `P(Close>Open)` 改成**盤中預期報酬率** `r=(adjusted_close/adjusted_open)-1`，模型預測 `r>0` 則 UP，否則 DOWN。分類模型原來使用 `P(UP)>=0.5`。若已知條件期望報酬，`sign(E[r|x])` 對 Signed AR 才是理想決策，不需要以 0.5 的上漲機率決定；**但本次 Huber 損失並不在數學上等於直接最大化平均報酬**。

**完全相同的七段 Walk-Forward（2023 H1～2026/05）**；只從老師 `fin_pred_data.zip` 讀出 2026/06/01 前 **77,674 筆**，訓練專用補值／標準化，保留 Logistic 分類比較組。**沒有評估先前已開封 2026/06～08 的 64 天，也不是正式 Phase 1 的 84 天成績**。本次仍未取得真正的外部 TAIFEX 夜盤價或 FinMind 融資融券檔。

| 模型 | 七段平均 Signed AR | 勝 Always Down | 平均 UP 預測比例 |
|---|---:|---:|---:|
| Always Down | +0.0425% | — | 0% |
| Logistic（原 Global2） | +0.0463% | 2/7 | 0.35% |
| Spline Logistic＋法人（原 E3.0） | +0.0625% | 4/7 | 1.69% |
| 預期報酬：Ridge＋Spline／法人 | +0.0609% | 4/7 | 26.43% |
| **Huber-LightGBM：只有 NASDAQ、VIX** | +0.0390% | 2/7 | 18.63% |
| **Huber-LightGBM：Core 9 特徵** | **+0.0660%** | **5/7** | 33.32% |
| **Huber-LightGBM：擴充 14 特徵** | **+0.0785%** | **6/7** | **32.98%** |
| 一般 LightGBM：14 特徵 | +0.0586% | 4/7 | 43.28% |
| HistGradientBoosting 回歸：14 特徵 | +0.0683% | 5/7 | 41.80% |

![E4.0：不同回歸與分類模型的七段平均 AR](results/E4.0/comparison.svg)

**14 特徵內容**：美股已按台灣日期標示的 NASDAQ 夜間報酬、VIX 變化（2）；昨日個股盤中／隔夜報酬（2）；前日外資／投信／自營商淨買超除以成交量、外資持股比率及變化（5）；前日 TX_OI 變化、5 日盤中平均、20 日收盤報酬波動、20 日相對成交量、5 日收盤動能（5）。**所有個股欄位均使用昨天或更早資訊**；US Global 全期間原始時戳／休市仍待完全核對。TX_OI **不是**期貨夜盤價。

**更好的方向仍不等於已證明的模型**。Huber-LightGBM 14 特徵平均 AR 雖然較高，而且 6/7 段勝 Always Down，對 Always Down 的提升約 **+0.0360 個百分點**。將每日 50 股一起視為同一交易日、在每段內做五個交易日的區塊 Bootstrap（5,000 次），該差距探索性 95% 區間 **[−0.0023,+0.0792] 個百分點**；相對 E3.0 Spline Logistic＋法人則 **[−0.0152,+0.0475]**，**都包含 0**，加上我們已經試過多組模型，不能宣稱確定提升。事後移除 2024/08/07、2025/04/08、11、15 後，Huber 平均 AR 仍約 +0.0770%，相對基準 +0.0561%，勝 5/7 段。

**Accuracy 反而較低**：Huber-LightGBM 14 特徵約 53.18%，Spline Logistic＋法人約 55.83%；但 Huber 的 AR 更高，因為 AR 考慮實際漲跌幅度，而不只是猜對次數。此外 Huber 的回歸 RMSE 約 **1.8307 個百分點**，與「永遠預測 0 報酬」的約 **1.8325 個百分點**非常接近；數值預測能力仍然很弱，不應將其當作精確的股票價格預言。

[詳細實驗報告](docs/E4_0_RETURN_REGRESSION.md) · [可重跑 Python](experiments/e4_0_return_regression.py) · [13 種模型平均結果](results/E4.0/summary.csv) · [五日區塊 Bootstrap](results/E4.0/paired_block_bootstrap.csv) · [事件敏感度](results/E4.0/event_sensitivity.csv)

**下一步較值得做的不是把多項式再升到五次，而是固定這個基準後，嘗試「市場共同報酬＋個股相對報酬」的雙層模型**，同時保留全新未見時段做最後檢驗。

<a id="e32"></a>
## E3.2 — 全部 E1.4～E3.0 放到相同的 64 天（已開封歷史測試）

這是依使用者要求**補做的同期比較**，不是修改 E1.4～E3.0 原本的七段 Walk-Forward，也不是重新選參數。所有模型沿用既有特徵、公式、正則化與分類門檻，**僅使用 2026/06/01 以前共 77,674 筆資料訓練**，然後在 2026/06/01～08/31 的 **64 天 × 50 家＝3,200 筆**歷史結果上各評估一次。官方 Phase 1 網頁要求 **84 天 × 50＝4,200 筆**；老師 ZIP **只到 8/31**，剩下 20 天沒有答案，不能宣稱本表是完整官方分數。

| 策略／模型 | 64 日平均 Signed AR | Accuracy |
|---|---:|---:|
| **E0.1：照昨天方向** | **+0.1411%** | 52.38% |
| E1.5 四特徵四次 Logistic | +0.0319% | 53.34% |
| E1.5 四特徵三次 Logistic | +0.0315% | 53.25% |
| **E3.0 Spline＋法人** | **+0.0286%** | 53.59% |
| E3.0 指定非線性＋法人 | +0.0265% | 53.75% |
| E1.5 兩 Global 四次／五次 | +0.0236% | 53.47% |
| E3.0 淺層 Gradient Boosting | +0.0082% | 53.38% |
| E2.0 Random Forest（舊結果） | −0.0535% | 52.59% |
| E1.4 兩 Global 一次 Logistic | −0.0548% | 52.66% |
| **Always Down** | **−0.0548%** | 52.66% |

**特別注意 2026/06/08**：兩 Global 四次 Logistic 只在那天預測 **50 家全部上漲**，其他 63 天全部預測下跌，**這一天提供了其全部相對 Always Down 的改善**；E3.0 Spline＋法人相對 Always Down 的改善也有 **約 94.4%** 來自這一天。如果事後少算 6/8，四特徵四次 AR 只剩 **+0.0019%**、Spline＋法人 **−0.0112%**，但 E0.1 跟昨天方向還有 **+0.1511%**。這是**穩健性診斷，不是允許刪除有利／不利的事件日**。

E1.6 的模擬**三態交易**（可空手）另外測了固定 δ=0.04：兩 Global 四次 Logistic **64 天平均模擬毛報酬 +0.0649%／股票日**，交易 **90.63%** 的機會；若純假設每次交易總成本 0.1%，則約 **−0.0257%**。**三態不能填入老師只收 0/1 的競賽答案**；δ 已在開發期間探索過，不能宣稱獨立新優勢。

**完整 28 個模型的 CE／Accuracy／AR／UP 次數**：[CSV](results/E3.2/model_metrics_64d.csv)。**詳細方法、特殊日、Bootstrap 不確定性與警語**：[E3.2 報告](docs/E3_2_OPENED_64D_COMPARISON.md)。這段 64 日早就看過，不能再以它挑選模型或門檻。Global 美股資料的全歷史 09:00 可得性仍需核對，這一輪也**沒有引入外部台指期夜盤價格／FinMind 融資融券**。

<a id="e30"></a>
## E3.0 — 法人特徵＋Spline 與特殊事件影響（2026-11-11）

**重要資料界線：本次已實測的新增特徵全部來自老師原有 `fin_pred_data.zip`**：前一股票交易日外資／投信／自營商淨買賣超（各除以前日個股成交量）、外資持股比率與前日變化，以及 `TX_OI`（**台指期未平倉量**，不等於台指期夜盤價格）。真正的 **台指期 TX 夜盤價格／振幅／量** 與 **FinMind 融資融券**仍尚未取得完整歷史檔，沒有在此次 E3.0 裡回測。台灣交易日 09:00 前公布時間、台美假日及 Global 完整歷史時間戳仍需稽核。

選模：固定過去七段 **Expanding Walk-Forward**（2023 H1～2026/05），**不使用已開封的 2026/06～08 Test**。比較原先兩個 Global 預測變數（已對齊台灣日期的前晚 NASDAQ 報酬、VIX 變化）、加入法人與個股昨日資訊、針對性非線性、Spline Logistic（只讓兩個 Global 變數平滑彎曲，其餘法人欄位線性進入模型）以及淺層 HistGradientBoostingClassifier。邏輯斯模型使用固定 `C=0.1`，每 Fold 僅在 Train 上擬合標準化、缺值補值和 Spline。

| 方法 | 七段平均 CE ↓ | 平均 Signed AR | 七段勝過 Always Down |
|---|---:|---:|---:|
| 兩個 Global，一次 Logistic | 0.686829 | +0.0463% | 2/7 |
| 兩個 Global＋法人，一次 Logistic | 0.686904 | +0.0497% | 4/7 |
| 只有兩個 Global 的 Spline | **0.686565** | +0.0612% | 1/7 |
| **兩個 Global Spline＋前日法人** | **0.686654** | **+0.0625%** | **4/7** |
| 兩個 Global＋法人＋有方向平方項 | 0.686924 | +0.0495% | 5/7 |
| 兩個 Global，完整四次 Logistic | 0.687050 | +0.0739% | 2/7 |
| 淺層 Gradient Boosting Tree | 0.687615 | +0.0407% | 2/7 |

**重要：Spline 加法人雖在部分指標更均衡，但不是已證明的改善**。只比不含法人的同樣 Spline，平均 AR 僅從 +0.0612% 到 +0.0625%，多 **約 +0.0013 個百分點**，小到需要嚴格不確定性分析。

### 哪些日期對 E3.0 影響最大？

以下是同一天指定 50 家股票的平均模擬盤中報酬，**Spline＋法人**相對 **Always Down** 的差異：

| 日期 | Spline＋法人當日平均報酬 | 比 Always Down 多幾個百分點 |
|---|---:|---:|
| **2025-04-11** | +5.110% | **+10.220** |
| 2025-04-15 | +1.321% | +2.702 |
| 2025-04-08 | +1.243% | +2.486 |
| 2025-03-11 | +0.941% | +1.965 |
| 2024-12-19 | +0.968% | +1.889 |
| **2024-07-29** | **−1.589%** | **−3.155** |
| 2024-08-06 | −0.607% | −1.215 |

**事後不計事件日的敏感度（模型照常訓練，絕不把事後挑選的日期從訓練中移除）：**

| 七段平均 | Spline＋法人 | Always Down | 模型領先 |
|---|---:|---:|---:|
| 全 819 日 | +0.0625% | +0.0425% | **+0.0200 個百分點** |
| 暫不計 2025/04/11 | +0.0564% | +0.0489% | +0.0075 個百分點 |
| 暫不計 2025/04/08、11、15 | +0.0534% | +0.0524% | **+0.0011 個百分點** |

單單 2025/04/11 的極端**盤中反彈**就佔去大部分觀察到的提升；在這一天**不加法人**的 Global-only Spline 也獲得**完全相同**的報酬，所以不能把這一天的成功歸功於新法人資料。反過來 2024/08/07 也是重大反彈日，但 Spline＋法人和 Always Down 當日都 **−3.253%**；E1.5 四次模型才在當天做多得到 +3.253%。這說明兩種非線性模型對極端市場情況的反應並不一致。

[完整 E3.0 程式](experiments/e3_0_chip_spline_ablation.py) · [七段模型比較](results/E3.0/candidate_summary.csv) · [特殊日明細與 Nasdaq/VIX 盤前值](results/E3.0/important_dates.csv) · [事件敏感度](results/E3.0/event_sensitivity.csv) · [設置](results/E3.0/config.json)

**結論：** 這一輪值得繼續研究市場狀態，但不應把「排除大型事件後比較好」當成可部署策略。下一輪應預先定義事件／高波動條件，再做逐日區塊的穩健性評估與未來真正未見期間的驗證。

<a id="e16"></a>
## E1.6 — 遇到沒把握的訊號，能不能「不買也不賣」？

**這是自訂模擬策略，不是老師正式 Phase 1／Phase 2 的競賽 AR。** 官方仍要求對每支股票填 `0/1`，而模擬中的空手 `position=0` 表示當天沒有部位，不等於官方「預測下跌」的 `0`。一開始每天都沒有持倉、只模擬開盤到收盤；做多 = +1，放空 = −1，觀望 = 0。

沿用 E1.5 **Global2（NASDAQ 前晚報酬、ΔVIX）** 的一次與四次 Logistic Regression，固定 `C=0.1`，七段 2023 H1～2026/05 **Expanding Walk-Forward**。沒有評估先前已開封的 2026/06～08 Test。新增**信心觀望帶** `δ`：

```text
p(今天上漲) > 0.50 + δ  → 做多
p(今天上漲) < 0.50 - δ  → 做空
其他                       → 空手觀望
```

比較 `δ = 0 / .01 / .02 / .03 / .04 / .05 / .06 / .08 / .10`，以及「只做多、否則觀望」和「僅在前晚 NASDAQ 極端波動才交易」等版本。

| 策略 | 有交易的股票日比例 | 平均每個股票日模擬報酬（含未交易 0） | 七段勝 Always Down |
|---|---:|---:|---:|
| Always Down（每天做空） | 100% | +0.0425% | — |
| 一次 Logistic，δ=0 | 100% | +0.0463% | 2/7 |
| 四次 Logistic，δ=0 | 100% | **+0.0739%** | 2/7 |
| **四次 Logistic，δ=0.04（空手帶 0.46～0.54）** | **84.5%** | **+0.0586%** | **6/7（事後挑選）** |
| 四次 Logistic，只做多／否則空手 | 1.2% | +0.0157% | 3/7 |
| 永遠空手 | 0% | 0% | — |

![E1.6 觀望寬度 vs 模擬報酬／交易涵蓋率](results/E1.6/abstention_comparison.svg)

**非常重要的穩健性檢查：**

1. `δ=0.04` 的 **6/7** 是在看過多個候選門檻後得知的，帶有 Multiple Testing／Selection Bias。改成**每段只利用先前驗證時段選 δ**，四次模型的平均模擬報酬只有 **+0.0568%**，僅 **2/7 段**勝 Always Down。不要稱固定 δ=0.04 是已驗證的優良策略。
2. 原始模型照常訓練，**只在事後比較數字時暫時移除 2024/08/07 與 2025/04/11**，不是重新篩訓練集。固定 `δ=.04` 的七段平均模擬報酬由 **+0.0587%** 變 **+0.0487%**，同期間 Always Down 由 **+0.0425%** 變 **+0.0527%**，優勢消失。兩個交易日的 50 家股票高度共變，不能當 100 次獨立事件。
3. 如果假設**每筆已執行交易來回成本 0.10%**（純示意，非聲稱真實費率），`δ=.04` 的平均淨值約 **−0.0258%／股票日**。交易成本與放空可行性非常關鍵。

**市場事件是否反映在盤前特徵？** 2024/08/07 的前晚 NASDAQ +1.03%、ΔVIX −10.86；2025/04/11 前晚 NASDAQ −4.31%、ΔVIX +7.10。部分事件已反映在已知 Global 指標，但**開盤以後突發的事件不可預知**。目前不能因為事後知道哪些日子對模型最有利，就在訓練時刪除它們；應使用當時已知的高波動特徵標記市場狀態，並另做事件剔除的結果敏感度分析。

**下一步：** 不要急著把 `δ=.04` 當定案。更合理的是在歷史 Walk-Forward 內用**預測盤中報酬（有正負大小）與交易成本**來決定何時交易，而不只依據分類機率距離 0.5 的大小。所有新假設要在未見過的未來市場再驗證；全球資料的原始時間戳記與假日仍需全面核實。

[可重跑程式](experiments/e1_6_selective_trading.py) · [核心統計](results/E1.6/key_metrics.csv) · [時間順序選門檻](results/E1.6/sequential_threshold_selection.csv) · [兩個大事件敏感度](results/E1.6/shock_day_sensitivity.csv) · [實驗設定](results/E1.6/config.json)

<a id="e15"></a>
## E1.5 — 把特徵從一次展開到五次，真的有幫助嗎？

沿用 [E1.4](#e14) 的**完全相同的兩組盤前特徵**：`global2` = NASDAQ 前晚報酬、ΔVIX；`four` = 再加上各股昨天的盤中、昨天的隔夜報酬。**每組依序比較 1、2、3、4、5 次的完整多項式**（包含交互作用）。不是只加入 `x^5`，也包含所有較低次項。固定 L2 Logistic `C=0.1`，分類門檻 0.5；每段 Fold 都僅在 Train 擬合缺值補齊與兩階段 StandardScaler，使用和 E1.4 一樣的七段 Expanding Walk-Forward。**沒有讀取或用 2026/06～08 已開封 Test 的結果來選擇次數。**

| 2 Global 特徵 | 一次 | 二次 | 三次 | 四次 | 五次 |
|---|---:|---:|---:|---:|---:|
| 展開項數 | 2 | 5 | 9 | 14 | 20 |
| 平均 Validation CE ↓ | **0.686829** | 0.686989 | 0.686854 | 0.687050 | 0.687218 |
| 平均 Validation Signed AR | +0.0463% | +0.0420% | +0.0490% | **+0.0739%** | +0.0615% |
| 七段勝 Always Down | 2/7 | 1/7 | 1/7 | 2/7 | 2/7 |

| 4 特徵 | 一次 | 二次 | 三次 | 四次 | 五次 |
|---|---:|---:|---:|---:|---:|
| 展開項數 | 4 | 14 | 34 | 69 | 125 |
| 平均 Validation CE ↓ | **0.687047** | 0.690677 | 0.692062 | 0.689925 | **0.702159** |
| 平均 Validation Signed AR | +0.0414% | +0.0347% | +0.0375% | **+0.0456%** | +0.0361% |

所有七段的 Always Down 平均 Signed AR 約 **+0.0425%**。高次數沒有穩定改善機率品質；如果按原先決定的**最低平均 Validation CE 選模，最佳仍是 Global2 一次模型**。

![E1.5 高次 Logistic 的 Train／Validation CE 和七段 AR](results/E1.5/degree_comparison.svg)

**為什麼 Global2 四次 AR 看似特別好？** 它在 **2024 H2 只選擇 5 個交易日、2025 H1 只選擇 4 個交易日**讓股票預測 UP（這兩期間幾乎都同一天選 50 支）。單單 2024/08/07 就解釋該 Fold 的 **74%**、2025/04/11 就解釋該 Fold 的 **58%** 相對 Always Down 優勢。這表示平均 AR 的提高集中於極少數事件，**不能證明四次模型有跨期間穩定的預測優勢**。

**Overfitting 的證據：** 四特徵的一次到五次，平均 Train CE **0.687795 → 0.683143**（持續改善），但 Validation CE **0.687047 → 0.702159**（變差），表示更高次的模型雖然更能配合過去資料，卻容易受到極端值與市場環境變化影響。

[完整可重跑 Python 程式](experiments/e1_5_high_degree_logistic.py) · [候選與 7-Fold 平均數值 CSV](results/E1.5/candidate_summary.csv) · [特殊交易日集中性診斷](results/E1.5/event_concentration.csv) · [實驗設定](results/E1.5/config.json)。

**注意：** 這次仍使用老師已對齊台灣日期的美股 Global 欄位，全歷史休市與資訊發布時間尚需審核，且只報告歷史 Development / Validation，不提供新的獨立 Test 成績。

<a id="e14"></a>
## E1.4 — 精簡二次 Logistic：極端預期會造成盤中下跌嗎？

**研究問題：** 若美股前一晚極端樂觀／悲觀，台股盤中是否都較容易下跌，中間情況反而較易上漲？這相當於 Logistic Regression `sigmoid(b0+b1*x+b2*x²)` 裡的 **負二次係數**、頂點落在合理資料範圍的倒 U 型假說。另一種不同的機制是 **「合理價 − 實際開盤價」** 的*有方向*價差，必須保留正負號：若僅平方，反而會把太便宜與太貴的情況混成一類。**正式開盤價在台北 09:00 截止前未知，絕不能當天放進 Feature**。

這次只留 4 個事前可得的變數：**Global 已按台灣日期對齊的 NASDAQ 前晚報酬、前晚 VIX 變化、個股昨天盤中報酬、個股昨天隔夜報酬**。使用 **2023 H1～2026 Jan–May 的七段擴展式 Walk-Forward**、固定 L2 `C=0.1`、分類門檻 0.5、每 Fold 僅用 Train Fit 中位數 Imputer／StandardScaler。沒有讀取 2026/06～08 已開封的歷史測試標籤。

| 變體 | 項數 | 七段平均 Val CE ↓ | 七段平均 Signed AR | 勝 Always Down 段數 |
|---|---:|---:|---:|---:|
| **Global2 Linear（NASDAQ + ΔVIX）** | **2** | **0.686829** | +0.0463% | 2/7 |
| Global2 完整二次 | 5 | 0.686989 | +0.0420% | 1/7 |
| 四特徵 Linear | 4 | 0.687047 | +0.0414% | 3/7 |
| **四特徵＋Global 兩個平方項** | **6** | 0.687347 | **+0.0525%** | **3/7** |
| 四特徵＋NASDAQ、昨日隔夜的平方與交互項 | 7 | 0.688578 | +0.0340% | 4/7 |
| 四特徵完整二次（平方＋交互） | 14 | **0.690677** | +0.0347% | 3/7 |
| Always Down | — | — | +0.0425% | — |

這些是七段 Validation 平均值，**不能直接當成獨立 Test 成績**。Global2 Linear 平均 CE 最好，但不是最多 AR；六特徵模型 AR 略高，但七段僅 3 段勝過 Always Down，尚無穩定優勢。

### 實際資料支持倒 U 型嗎？

把 **2020～2025** 每個台股交易日對應的 NASDAQ 前晚報酬，按**不同交易日**（不是 50 個彼此獨立的股票）分成 10 組，觀察 50 家當日盤中平均報酬：

![E1.4 NASDAQ 前晚報酬十分位與台股盤中報酬](results/E1.4/nasdaq_deciles.svg)

NASDAQ 最低 10%（前晚跌幅大於約 **1.81%**）台股盤中平均 **+0.0807%**；最高 10%（前晚上漲大於約 **1.76%**）台股盤中平均 **−0.0874%**。中間組並沒有明顯比兩端更好，**目前不支持「兩側都下跌、中間上漲」的對稱倒 U 型**；反而可以觀察到極端利空後盤中可能反彈、極端利多後可能回落的**非對稱現象**。仍需分年份驗證、按交易日估計不確定性，避免把 2020 年極端事件當穩定規律。

**注意 Global 對齊仍未完成全期間可得時間戳記核實。** 此次用的是課程 Global CSV 已按台灣日期對齊的美股欄位（已抽樣核對 US 實際收盤日），與 E1.2 多延後一個台股交易日的舊版特徵不同；所以不應把 E1.2 vs E1.4 數值差異都歸因於二次項或特徵刪減。

[重跑 E1.4 程式](experiments/e1_4_reduced_quadratic.py) · [七段平均結果](results/E1.4/candidate_summary.csv) · [NASDAQ 十分位數據](results/E1.4/nasdaq_decile_intraday_2020_2025.csv)

<a id="e20"></a>
## E2.0 — Random Forest：非線性模型真的比較好嗎？

這是第一個 **Tree-based Model（模型家族有別於 E1.x 的 Logistic Regression）**，而不是先前規劃的 Gradient Boosting。使用與 E1.x **完全相同的 11 個 lagged Features**、一個模型合併 50 支股票；Random Forest 不需要標準化，但 Missing Values 仍用各 Train Fold 的中位數填補。

**Walk-Forward 的選模方式：** 每一段只用驗證起日前的歷史訓練，按 2023H1、2023H2、2024H1、2024H2、2025H1、2025H2、2026 Jan～May 共 **7 個時間窗口**評估。三組 Random Forest 設定均為 80 棵樹、Random State 42：

| 預先設定 | 最大深度 | 最小葉節點樣本 | 平均 Val CE ↓ | 平均 Val AR | 勝過 Always Down 幾段 |
|---|---:|---:|---:|---:|---:|
| **RF-small（選中）** | **4** | **200** | **0.687360** | +0.0409% | 3/7 |
| RF-medium | 8 | 100 | 0.687775 | +0.0479% | 3/7 |
| RF-deeper | 12 | 40 | 0.688630 | +0.0567% | 3/7 |

**選模指標事先固定為平均 Validation Cross Entropy 最小**，所以選 RF-small。注意：較深的樹雖然在這幾段的平均 AR 較高，但 CE 反而更差；不能看到後來的測試結果再改選擇規則。

![Random Forest 各 Walk-Forward 時段的 Validation AR 和 CE](results/E2.0/walk_forward_metrics.svg)

選好後，**重新使用 2020～2026/05 的全部 77,674 筆股票日資料訓練**，最後僅報告之前 E0.1/E0.2 已開封的 **2026/06～08**（64 天、3,200 筆）。為公平比較，另將原始 11-Feature Logistic Regression 用**同一份截至 2026/05 的資料重新訓練**。

| 模型 | 歷史 Test CE ↓ | Accuracy | Test AR | 預測 UP 比例 |
|---|---:|---:|---:|---:|
| **E2.0 RF-small** | **0.695717** | **52.59%** | **−0.0535%** | **0.25%（8/3200）** |
| 同資料重訓 Logistic | 0.696809 | 52.44% | −0.0589% | 1.34% |
| Always Down | — | 52.66% | −0.0548% | 0.00% |
| E0.1 昨天方向（先前定義） | — | 52.38% | **+0.1411%** | 47.09% |

**結論：Random Forest 沒有證明找到穩定的預測能力。** 雖然模型能切出非線性條件，但最後 **99.75% 都預測下跌**，幾乎等同 Always Down；Validation 七段也僅有 **3 段勝過 Always Down**。模型預測的平均上漲機率在 Test 約 **44.51%**，但要跨過固定的 50% 分類門檻很少，這也是「幾乎全預測下跌」的直接原因。調整門檻也許會改變 AR，但**絕不能直接用已開封的 2026 Test 選門檻**。

![2026 Jun–Aug RF、Logistic 與 Always Down 的示意複利曲線](results/E2.0/opened_test_equity.svg)

**Feature Importance（樹節點分割的 impurity 下降量）**：Nasdaq 約 23.1%、S&P 500 約 19.2%、VIX 約 15.3%，三者合計約 57.6%。這**不是因果影響，也不保證可用於真正當日 09:00 前的預測**；需要先核對全球市場欄位發布時間。

![RF-small 的 Feature Importance](results/E2.0/feature_importance.svg)

> **重要限制：** 2026/06～08 先前已用於 E0.1/E0.2 的分析，這裡只是「相同歷史區間的描述性結果」，**不是全新 pristine Test**，不得再拿它選超參數／決定門檻。使用的全球欄位仍是前一股票交易日的簡化日期對齊，尚未核實台北當日 09:00 時實際可得性。圖中模擬複利不是競賽平均 AR，也沒有扣成本。

[完整可重跑程式](experiments/e2_0_random_forest.py) · [7 個 Fold 的 21 筆數據](results/E2.0/walk_forward_folds.csv) · [超參數比較](results/E2.0/candidate_summary.csv) · [測試集匯總](results/E2.0/split_metrics.csv) · [實驗設定](results/E2.0/config.json)

<a id="handoff"></a>
## 新聊天室／原始檔案銜接

**先閱讀 [PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md)**，再閱讀 [課程兩份 PDF 說明與文字擷取](docs/COURSE_SOURCE_GUIDE.md)、[資料結構與版本 SHA](docs/DATA_MANIFEST.md)、[能否預測的實驗性分析](docs/PREDICTABILITY_RESEARCH.md)。GitHub 上另有原始 `final.pdf`（4 頁）與 SDAI 說明 PDF（26 頁）的**文字擷取版本**，可供搜尋，但圖片／頁面版面需要原始 PDF。

**原始 `fin_pred_data.zip`、二進位 PDF 和 submission 範本沒有直接放進 GitHub**。課堂教材明確限制不得把原始資料集分享給非修課人士，也不得用於本競賽以外的用途。Private Repo 不是零風險保障，且資料保密不能取代防止 Look-ahead Leakage。原始輸入資料請保存在本人受控的位置，新聊天室如需實際重跑可重新提供 ZIP／原始 PDF。2026/06～08 的 `y` 已存在 ZIP，且**本次 E0.1／E0.2 已在固定規則後正式打開測試**，因此不再是完全未查看的保留測試集；現有 ZIP 沒有完整 2026/09 資料。

**最新驗證觀點：** 2020～2025 年的 50 支指定股票中，「昨天同方向」策略準確率約 50.30%，AR −0.0220%，弱於 Always Down 的 +0.0281%。E1.0～E1.3 也未穩定勝過簡單基準，因此**目前尚無可靠可預測性的證據**。詳細見 [PREDICTABILITY_RESEARCH.md](docs/PREDICTABILITY_RESEARCH.md)。

<a id="e01"></a>
## E0.1 — 只跟著昨天的漲跌買，真的會有效嗎？（最新基準實驗）

**2020～2025：50 支指定股票，1,458 個交易日、72,874 筆可使用「昨日方向」的樣本。** 不需要 ML 訓練，僅以該股前一個可用交易日的 `y` 判斷今日：

| 版本 | 昨天 UP | 昨天 DOWN | 平均每筆股票交易日報酬 | 6 年示意複利終值（起始 1） |
|---|---|---|---:|---:|
| **E0.1-A 跟昨天方向** | 今天做多 | 今天做空 | **−0.0220%** | **0.713** |
| **E0.1-B 只買不放空** | 今天開盤買、收盤賣 | 今天持有現金 | **−0.0251%** | **0.686** |
| Always Down 對照 | 今天做空 | 今天做空 | **+0.0281%** | **1.442** |
| Always UP 對照 | 今天做多 | 今天做多 | −0.0281% | 0.635 |

E0.1-A 的方向正確率為 **50.30%**。昨天上漲的股票，今天開盤到收盤的平均報酬 **−0.0557%**；昨天未上漲的股票，今天平均 **−0.0056%**。因而「跟昨天追漲」沒有顯示有效的持續性。

**那為什麼這些股票的長期股價圖可能還是上漲？** 因為我們研究的是**開盤→收盤**，不是前收盤→今天收盤。2020～2025 有效樣本中，平均**隔夜報酬（昨收→今開）約 +0.1337%**，平均**盤中報酬（今開→今收）約 −0.0281%**，平均**收盤到收盤報酬約 +0.1043%**。所以長期價格上升與盤中做多策略虧損可以同時發生。這些都是分別計算的等權樣本平均，**不能直接相加當精確複利報酬**。

![E0.1 Monthly sampled equity curves](results/E0.1/equity_curve_monthly_2020_2025.svg)

圖中是**每天模擬複利、每月底擷取一次資產值**；不是 50 支股票本身的價格趨勢，也不能把資產總報酬直接當成競賽 AR。

![E0.1 Year-by-year signed returns](results/E0.1/yearly_ar_2020_2025.svg)

> 上述**平均報酬**按股票交易日計算；**模擬資產終值**則把每天 50 支股票等權配置的收益率做複利，兩者不是同一個指標。忽略交易成本、稅、滑價、放空限制，且使用還原開收盤價，**不應視為真實可交易績效**。E0.1-B 是買／現金的投資示意，不是競賽要求每個股票都預測 0/1 時可以直接用來算 AR 的策略。E0.1 最初的 2020～2025 研究未使用 2026 年 6～8 月；但本次對照實驗已正式評估該時段，詳見 [2026 測試](#test-2026)。

[重跑程式](experiments/e0_1_follow_yesterday.py) · [逐年結果](results/E0.1/period_metrics.csv) · [實驗設定](results/E0.1/config.json)

<a id="model-summary"></a>
## 最新模型結果（2026-11-10）

<details open><summary><strong>目前進度：Logistic Regression Baselines</strong></summary>

**已完成 E1.3：固定頻率 sin/cos 特徵消融比較。** 在相同 11 個 lagged 特徵上，分別測試一次項（11 維）、只用 sin/cos（22 維）及一次項 + sin/cos（33 維）；**沒有二次項、也沒有跨特徵交互作用**。加入一次項 + sin/cos 的 Validation CE **0.684361**，比 E1.0 約 **0.685829** 更低；但 2025 下半年 Test AR **+0.0603%**，仍輸給 Always Down **+0.0715%**。實驗顯示更好的 CE 不等於更好的投資方向。

</details>

| ID | 方法 | 選擇方式 | Validation AR | Test Accuracy | Test AR | Test 預測上漲比例 |
|---|---|---|---:|---:|---:|---:|
| E0.0 | Always Down（對照） | 固定 0 | +0.0154% | 57.43% | **+0.0715%** | 0.00% |
| E1.0 | Logistic Regression（sklearn） | 預設收斂 | +0.1026% | 57.19% | +0.0647% | 1.47% |
| E1.1 | Logistic Regression（Mini-batch + Early Stopping） | 最低 Validation CE | +0.1016% | 57.35% | +0.0680% | 0.96% |
| E1.2 | Polynomial Degree 2 + Logistic Regression（77 項） | 最低 Validation CE | +0.0181% | 56.86% | +0.0630% | 3.56% |
| **E1.3-A** | **一次項（重跑 Linear Baseline）** | **最低 Validation CE，C=0.1** | **+0.1026%** | **57.19%** | **+0.0647%** | **1.47%** |
| **E1.3-B** | **只有 sin/cos，22 項** | **最低 Validation CE，C=1** | **+0.0201%** | **57.33%** | **+0.0687%** | **1.07%** |
| **E1.3-C** | **一次項 + sin/cos，33 項** | **最低 Validation CE，C=1** | **+0.1082%** | **57.02%** | **+0.0603%** | **2.24%** |

> 以上來自 **2025 下半年本地 Test**，非平台的 Phase 1/2 Leaderboard。AR 是老師的模擬報酬指標，未扣交易成本。數值從 `results/` 中的聚合實驗資料產生。

![不同實驗的 AR 比較](results/comparison_ar.svg)

### 較新的 Holdout（2026 年 1～5 月，95 交易日）

為了觀察模型是否能適應後來的市場，我們另外評估 **2026 年 1～5 月的 4,750 筆資料**，不含 Phase 1 的 6～9 月日期：

| E0.0 Always Down | E1.0 | E1.1 | E1.2 |
|---:|---:|---:|---:|
| **+0.1550%** | +0.1444% | +0.1477% | +0.1547% |

E1.2 幾乎追平 Always Down，但仍未超越。**這個期間已經被我們檢視，之後不能再當作沒有看過的全新 Test 反覆調參。** 2025 下半年 Test 也已多次檢視。原始數值見 [2026 Holdout 比較 CSV](results/E1.2/holdout_2026_comparison.csv)。

<a id="e13"></a>
## E1.3 — sin/cos 特徵實驗（不加二次項）

固定原本 11 項特徵與時間切分。先用 **Train-only** 的 Median Imputer、StandardScaler 取得 `z`，再比較三種特徵：A=`z`（11 項）；B=`sin(z), cos(z)`（22 項）；C=`z, sin(z), cos(z)`（33 項）。此處 `z` 已標準化，sin/cos 使用固定頻率 **每 1 個 Train 標準差 = 1 radian**，並不代表 RSI 或成交量真的有這種週期。**沒有 `z²` 或 `z_i z_j`**。

三種版本各自用 2025 上半年 Validation CE，從 `C={0.001,0.01,0.1,1}` 選出正則化強度，保持 2025 下半年與 2026 年 1～5 月資料只供歷史診斷。

![E1.3 Validation CE and AR by C](results/E1.3/validation_by_c.svg)

![E1.3 historical split AR](results/E1.3/split_ar.svg)

關鍵觀察：E1.3-C 的 Validation AR **+0.1082%**；2025 下半年 **+0.0603%**；2026 年 1～5 月 **+0.1547%**。三組模型仍未穩定超越 Always Down。

**為什麼 Validation 好卻無法延續？** 把每筆「預測下跌」視為基準時，模型預測上漲部分所帶來的增量滿足：

`AR(model) − AR(always down) = 2 × 預測上漲比例 × 預測上漲股票的實際平均盤中報酬`

E1.3-C 在 Validation 預測上漲的股票，其實際平均盤中報酬 **+1.5208%**；在 2025 下半年卻是 **−0.2501%**。這是它在 Validation 領先、後來卻落後的直接數值原因。三角函數也不是免費的獨立資訊：`sin(z) ≈ z`、`cos(z) ≈ 1 − z²/2`（z 小時），且 11 個股市指標並非自然週期變數。訓練期上漲佔比 **45.35%**，2025 下半年只有 **42.57%**，顯示類別分布也有漂移。

### Validation 對單一事件的敏感度（事後診斷）

我們將 E1.3-C 的 Validation AR 拆分到各個交易日，發現 **2025-04-11** 這一天平均盤中報酬 **+5.1099%**、50 支股票全部被模型預測為上漲。這一天單獨解釋了模型相對 Always Down 的 **94.9% Validation AR 優勢**。

| 同一個 Validation 期間 | 全部 116 天 | 事後排除 2025-04-11（115 天） |
|---|---:|---:|
| Always Down | +0.0154% | +0.0599% |
| E1.3-A 一次項 | +0.1026% | +0.0591% |
| E1.3-C 一次項 + sin/cos | +0.1082% | +0.0647% |

從公開市場新聞看，當週台股因美國關稅政策急轉、先連日重挫後反彈；**4 月 11 日開低走高、終場上漲 528.74 點**。這提供了事件背景，但無法單憑新聞確認模型究竟學到哪個因果訊號。來源：[中央社 2025-04-11 台股一週回顧](https://www.cna.com.tw/news/afe/202504110229.aspx)。

此項排除僅為 **敏感度分析**：不是資料清洗指令、不是新訓練結果，也不代表可以事後刪除不利樣本。股票同日高度相關，應按**交易日**觀察平均貢獻並做 Walk-Forward，不應把 50 支股票視為 50 次獨立成功。

詳見 [E1.3 詳細評估](results/E1.3/split_metrics.csv)、[預測上漲股票的實際報酬診斷](results/E1.3/predicted_up_diagnostics.csv)、[單日事件敏感度](results/E1.3/validation_outlier_sensitivity.csv)、[Feature 解釋](docs/FEATURES_AND_RSI.md)。

<a id="e12"></a>
## E1.2 — 二次多項式與正則化比較

與 E1.0 使用完全相同的 11 個 lagged 特徵，加入平方項和兩兩交互作用：`11 + 11 + 55 = 77` 項。對原始特徵與展開後的特徵都只用 **Train** 計算標準化參數。

![E1.2 C sweep — Cross Entropy and Validation AR](results/E1.2/validation_by_c.svg)

Train CE **0.684907**，Validation CE **0.695458**；相較線性模型 Train 表現提升，Validation 卻變差，可能是模型複雜度與特徵分布造成的泛化問題，需更嚴謹檢查。**這次選 C 的標準是 Validation CE，並非最大化 Validation AR。**

![E1.2 AR vs Always Down by split](results/E1.2/split_ar.svg)

> E1.2 沒有加入 sin/cos；是否使用週期基底應由具體假設決定，而不是看到非線性函數就加入。技術說明見 [RSI 與 Feature Guide](docs/FEATURES_AND_RSI.md)。

<a id="e11"></a>
## 訓練趨勢（E1.1）

每一個 Epoch：將 2020～2024 全部 Training Samples 看過一輪（Mini-batch Size 512，約 119 次參數更新），再用 **沒有參與訓練的 2025 上半年**計算 Validation 指標，保存 Validation CE 最佳的 `w`。

![E1.1 train vs validation loss](results/E1.1/loss_curve.svg)

![E1.1 validation AR by epoch](results/E1.1/validation_ar_curve.svg)

![E1.1 predicted up rate](results/E1.1/predicted_up_curve.svg)

Loss、AR、預測方向比例是**三個不同指標**：Validation CE 最低不一定代表 AR 最高。如果模型幾乎固定預測同一個類別，Accuracy 也可能看似不錯。

<a id="structure"></a>
## Repository structure

```text
html_fp/
├── README.md                          # 最新實驗、趨勢圖、最下方的研究日記
├── requirements.txt                   # Python 相依套件
├── .gitignore                         # 阻擋課程資料、金鑰、逐股真實標籤
├── data/README.md                     # 本地資料使用說明（不包含資料集）
├── docs/methodology.md                # 時間切分、11 個特徵、避免 leakage
├── docs/FEATURES_AND_RSI.md           # RSI 直覺、特徵與非線性解釋
├── docs/PROJECT_CONTEXT.md            # 新聊天室銜接：規則、進度、實驗、下一步
├── docs/TOP50_GLOBAL_INDICES.md       # 最新：50 家台股與 Nasdaq/S&P500/VIX 的隔夜／盤中關係
├── experiments/
│   ├── e0_1_follow_yesterday.py       # E0.1 跟昨日方向／買現金
│   ├── e0_2_follow_last_year.py       # E0.2 去年同日方向／買現金
│   ├── e1_0_logistic_baseline.py      # E1.0 sklearn Logistic Regression
│   ├── e1_1_logistic_early_stopping.py # E1.1 Mini-batch + Early Stopping
│   ├── e1_2_poly2_logistic.py         # E1.2 Polynomial Degree 2
│   ├── e1_3_trigonometric_logistic.py # E1.3 sin/cos 對照與 C 搜尋
│   ├── e1_4_reduced_quadratic.py      # E1.4 精簡非線性假設
│   ├── e2_0_random_forest.py          # E2.0 Random Forest + 7 段 Walk-Forward
│   ├── e0_3_follow_three_months.py    # E0.3 三個月前方向
│   └── e2_1_global_only_ablation.py   # E2.1 3 Global vs 11 features
├── scripts/plot_comparison.py         # 由聚合數值重繪比較圖
├── scripts/analyze_top50_global_indices.py # 50 家美股指標相關性計算
└── results/
    ├── comparison_ar.svg
    ├── E1.0/                           # 設定、權重、Train/Val/Test 聚合表
    ├── E0.1/                           # 昨日方向基準、歷年和 2026 測試
    ├── E0.2/                           # 去年同日、同一測試集比較及圖表
    ├── E1.1/                           # 設定、Epoch 紀錄、最佳 w、三張 SVG 曲線
    ├── E1.2/                           # C 搜尋、77 項權重、Holdout 與圖表
    ├── E1.3/                           # 三種變體、係數、AR 分解與圖表
    ├── E1.4/                           # 四特徵與二次項 WF、NASDAQ 分組圖
    ├── E2.0/                           # RF 七段驗證、模型比較、重要度與圖表
    ├── E0.3/                           # 三個月前簡單規則
    ├── E2.1/                           # Global-only 與完整特徵消融
    └── Top50/                          # 50 家與 Nasdaq、S&P 500、VIX、TAIEX 相關性
```

<a id="run"></a>
## 如何重跑

下載課程提供的 `fin_pred_data.zip`，放在**本機**（不進 Git），在專案根目錄執行：

```bash
python -m pip install -r requirements.txt
python experiments/e0_1_follow_yesterday.py --zip /path/to/fin_pred_data.zip
python experiments/e0_2_follow_last_year.py --zip /path/to/fin_pred_data.zip
python experiments/e1_0_logistic_baseline.py --zip /path/to/fin_pred_data.zip
python experiments/e1_1_logistic_early_stopping.py --zip /path/to/fin_pred_data.zip
python experiments/e1_2_poly2_logistic.py --zip /path/to/fin_pred_data.zip
python experiments/e1_3_trigonometric_logistic.py --zip /path/to/fin_pred_data.zip
python experiments/e1_4_reduced_quadratic.py --zip /path/to/fin_pred_data.zip
python experiments/e1_5_high_degree_logistic.py --zip /path/to/fin_pred_data.zip
python experiments/e1_6_selective_trading.py --zip /path/to/fin_pred_data.zip
python experiments/e4_0_return_regression.py --zip /path/to/fin_pred_data.zip
python experiments/e4_1_previous_3day_ablation.py --zip /path/to/fin_pred_data.zip
python experiments/e5_0_return_weighted_classification.py --zip /path/to/fin_pred_data.zip
python experiments/e2_0_random_forest.py --zip /path/to/fin_pred_data.zip --jobs 4
python experiments/e0_3_follow_three_months.py --zip /path/to/fin_pred_data.zip
python experiments/e2_1_global_only_ablation.py --zip /path/to/fin_pred_data.zip --jobs 4
python scripts/analyze_top50_global_indices.py --zip /path/to/fin_pred_data.zip
python scripts/plot_comparison.py
```

E1.1 可透過 `--epochs`, `--batch-size`, `--learning-rate`, `--l2`, `--patience`, `--seed` 修改訓練設定。E1.2 可用 `--c-grid` 指定候選 C，並輸出到 `results/E1.2/`。**不要依據已看過的 Test 結果持續調參。**

**換聊天室要接續：** 先閱讀 [PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md)，其中保存課程時程、各實驗定義、指標、資料限制和下一步。

E1.3 每個版本以 Validation CE 最低選 C，結果在 `results/E1.3/`。**注意：歷史 Test 與 2026 年 1～5 月已在先前實驗中反覆檢視，不能再作為不受污染的全新測試集。**

**資料安全：** 課程的 ZIP、逐股真實答案、提交 CSV、Live Training 的 Token 都不應上傳到 GitHub。請勿把公開或私人倉庫視為課程授權之外可共享資料的途徑。

<a id="roadmap"></a>
## 實驗設計與下一步

目前對 **同一批 50 支股票** 合併訓練一個模型。每列是「某支股票 × 某交易日」，預測日 `t` 只能使用 `t` 之前已取得的資料。資料依時間切成 2020～2024 Train、2025 上半年 Validation、2025 下半年 Test；詳見 [方法與限制](docs/methodology.md)。

我們已確認：**二次多項式與 sin/cos 都沒有穩定改善 AR**。目前優先進行不同市場時段的 Walk-Forward 評估、檢查股市資訊何時可得，以及找出哪些特徵真正有預測能力。正式競賽的資料對齊與提交流程仍需另行驗證。

### 最新已完成的比較與下一步

**E5.0 已完成，未取代 E4.0。** 下一個可考慮的是 **E5.1：市場共同報酬＋個股相對報酬**；目前只是研究計畫，尚未實測。所有新模型須保持 09:00 前資料可得性、七段時序驗證，並以真正未見日期檢驗。**2026/06～09 84 天與 11/10 單日已被觀察，不能當作全新的 Test。**

### 較早規劃的候選（部分現已完成；請以實驗總表為準）

| 預定編號 | 狀態 | 方法／更動 | 核心假設 | 評估方式 |
|---|---|---|---|---|
| **E0.3** | **下一個候選（未測）** | 昨日方向反轉、週期移動平均等非常簡單的預先固定規則 | 檢查可能的短期均值回歸或趨勢，而不是碰運氣選規則 | 先多時段 Walk-Forward；2026/06～08 已打開，不得拿來挑參數 |
| **時間驗證流程** | **優先改進** | Walk-Forward 資料切分、近期資料重訓與完整防 Leakage 檢查 | 先讓評估方式接近真正的未來預測，避免對單一年份過度樂觀 | 2026/06～08 已評估過 E0.1/E0.2/E2.0，現在只能當已開封的歷史比較，不可用它挑參數 |
| **資料對齊校正（優先）** | **尚未重跑模型** | 核對 Global 原始市場收盤日、台灣日期、休市日與資料可得時間，修正額外 Lag | 舊版 Global 特徵可能多延後一個交易日 | 只用歷史 Walk-Forward 選模，不動既有 E1/E2 成績 |
| **E2.2（待測）** | **未執行** | 修正後美股 Global Feature 的重新訓練與消融比較 | 測試真正前一晚 Nasdaq／S&P／VIX 在盤中是否有訊號 | 2026/06～08 已開封，不拿來選模或門檻 |
| **機率校準（後續）** | **未執行** | Random Forest 機率校準、分類門檻 | 檢查為何幾乎全判下跌 | 新實驗與資料對齊完成後再做 |

## 實驗編號規則

使用 `E主版.次版`：例如 `E1.0`、`E1.1`。

**主版 +1**：研究方向／模型家族／資料與目標定義有重大改變（如 Logistic Regression → Tree Models，或建立全新的動態訓練框架）。**次版 +1**：沿用同一主方法，調整特徵、訓練策略、超參數或修正驗證流程。新增實驗時，將結果圖表放到 `results/E主版.次版/`，在上方表格加入摘要，並於 README 最後的日記新增一列。

<a id="diary"></a>
## 實驗日記（依時間排序；新實驗加在最下面）

| 日期 | 實驗編號 | 更動細節 | 選模標準 | 結果與觀察 | 後續工作 |
|---|---|---|---|---|---|
| 2026-11-10 | **E0.0** | 新增 Always Down 對照，不需要訓練；相同 2025 資料切分 | 無 | Test AR **+0.0715%**；Test Accuracy **57.43%** | 讓所有後續 ML 模型至少和簡單策略比較 |
| 2026-11-10 | **E1.0** | 11 個 lagged 特徵；50 支股票合併；Median Imputer + StandardScaler + sklearn Logistic Regression | 預設求解收斂，未調參 | Test AR **+0.0647%**，Accuracy **57.19%**，Up 1.47% | 檢查模型是否陷入多數類別策略 |
| 2026-11-10 | **E1.1** | 改成 Mini-batch Gradient Descent（512）、LR 0.05、L2 0.001、Seed 42；每輪監測 Validation CE；Patience 12，回復最佳 `w` | **Validation CE 最小** | Best Epoch **13/25**，Val CE **0.685201**，Test AR **+0.0680%**，Up 0.96%；仍低於 Always Down | 比較 AR-based 選模、特徵消融和 Walk-Forward（新實驗再另編號） |
| 2026-11-10 | **E1.2** | 11 個 lagged 特徵 → 77 個二次多項式項（含平方與交互作用）；Train-only 標準化；L2 Logistic，C=0.001/0.01/0.1/1；增加 2026/01～05 Holdout | **最低 Validation CE**，最佳 C=0.001 | Val AR **+0.0181%**，2025 Test AR **+0.0630%**；2026 Holdout AR **+0.1547%**（Always Down +0.1550%）；仍大多預測下跌 | 暫不盲目增加 Degree；用多時段 Walk-Forward 驗證、特徵消融與 Tree-based 模型比較 |
| 2026-11-10 | **E1.3** | 比較 11 項 Linear、22 項 sin/cos only、33 項 Linear+sin/cos，固定頻率 1 rad/訓練標準差，沒有二次與交互項；各自掃 C=0.001/0.01/0.1/1 | **最低 Validation CE**，選 C=0.1/1/1 | Val AR **+0.1026%/+0.0201%/+0.1082%**；2025 Test AR **+0.0647%/+0.0687%/+0.0603%**；C 版本雖然 Val CE 最低但 Test AR 最差。預測上漲標的在 Val 平均 +1.52%，Test 平均 −0.25% | **E2.0 延後**：先比較 E0.1/E0.2，再改善跨時段 Walk-Forward |
| 2026-11-10 | **E0.1** | 新增「跟昨日方向」與「昨日上漲才買、否則現金」兩種無訓練策略；2020～2025 全 50 指定股票、72,874 筆有效樣本，另與 Always Down／UP 對照 | 無訓練／無調參；只看前一股票交易日 y | 跟昨天正確率 **50.30%**、平均 Signed AR **−0.0220%**；買／現金平均 **−0.0251%**；Always Down **+0.0281%**；方向跟隨的示意複利資產終值 **0.713** | **Tree E2.0 延後**；先嘗試簡單反轉／延續規則與更嚴謹 Walk-Forward；保留 2026/06～08 不查看 |
| 2026-11-10 | **E0.2（含 E0.1 2026 Test）** | 先固定去年同月同日的單股 y；若休市選上一交易日；與已固定的昨日方向做相同 2026/06～08（64 天、3,200 筆）歷史測試，另測只買／不交易 | 無訓練、無調參；第一次打開 2026/06～08 期間 | **2026 Test Signed AR：昨天 +0.1411%、去年 −0.0282%、Always Down −0.0548%**；只買／不交易 64 天示意累積 +6.32%／+0.74%；2021～2025 排名不同 | **2026/06～08 已非 pristine Test**；E2.0 延後，先做規則與 Walk-Forward 穩定性檢查 |
| 2026-11-10 | **E2.0** | 首次 RandomForestClassifier；11 個既有 lagged 特徵、80 棵樹；三組深度 4/8/12 與葉節點下限 200/100/40；用七段 Expanding Walk-Forward 選模型，接著用截至 2026/05 全部資料重訓 | **七段平均 Validation CE 最小**，選 RF-small（depth 4，leaf 200） | 2026/06～08 已開封 Test：CE **0.695717**、Accuracy **52.59%**、AR **−0.0535%**、預測 UP **8/3200**；略高於 Always Down（−0.0548%），明顯低於 E0.1（+0.1411%）。七段僅 3 段勝過 Always Down | 研究偏向下跌與機率門檻問題；只用歷史 WF 做選模，勿再根據已開封 Test 調參；驗證全球資訊 09:00 可得性 |
| 2026-11-10 | **E0.3** | 昨日／三個月前方向固定規則比較；三個月以前同月日若休市，取更早最近交易日；不訓練 | 無超參數選擇 | 2026/06～08 Accuracy **49.63%**，Signed AR **−0.0020%**，只買／不交易每股日平均 **+0.0264%**；同期 E0.1 **+0.1411%** | 季度規律不穩定，不能只看單一已開封 Test |
| 2026-11-10 | **E2.1** | 只取原本三個 Global 特徵（Nasdaq return、S&P 500 return、VIX level）與原 11 個特徵比較；同一 RF-small 設定及固定 C=1 Logistic，七段歷史 WF | 不根據 2026 Test 選參 | Global-only RF 平均 Val CE **0.687760**、Test AR **−0.0548%**；Global-only Logistic 平均 Val CE **0.687061**、Test AR **−0.0548%**；兩者全判 Down | 確認 Global 發布時間、報酬／機率與 AR 分離；再考慮門檻或其他 Global 欄位 |
| 2026-11-11 | **E1.4** | 利用 ZIP 事前已知的 NASDAQ、ΔVIX、昨日盤中／隔夜，固定 C=0.1、比較 2／4 個輸入的一次項、部分平方與完整二次（最多 14 項） | 七段 expanding WF 的平均 CE/AR；不讀 2026/06～08 Test | Global2 Linear 七段 CE **0.686829**；四特徵＋Global 平方項七段 AR **+0.0525%**、僅 3/7 段勝 Always Down；完整二次 CE **0.690677** 更差。NASDAQ 兩端分組沒有對稱倒 U，極端負 NASDAQ 後台股盤中平均 **+0.0807%**、極端正 NASDAQ 後 **−0.0874%** | 正式開盤價不可用於 09:00 前預測；全期間 Global 來源時間仍需核對；再做分年穩定性與不確定性分析 |
| 2026-11-11 | **E1.5** | 延續 E1.4，只用 2／4 個盤前已知的特徵，測一次～五次完整多項式 Logistic Regression；固定 C=0.1、七段 Expanding Walk-Forward | 比較每段 CE／AR，按七段平均 CE 解釋模型選擇，**未讀取 2026/06～08 Test** | Global2 四次平均 AR **+0.0739%**，但只有 **2/7** 段勝 Always Down，2024/08/07 和 2025/04/11 對收益貢獻高度集中；最佳平均 CE 是 Global2 **一次 0.686829**。四特徵五次 Val CE **0.702159**，Train CE 下降但 Validation 變差 | 高次項易 Overfitting；可優先檢驗少量有金融意義的非線性、分年和交易日區塊穩定性 |
| 2026-11-11 | **E1.6** | E1.5 Global2 一次／四次 Logistic 改成做多／放空／空手三態；比較觀望機率帶 ±0～0.10、只做多／觀望及盤前 NASDAQ 異常日策略 | 七段時序 WF，**已開封 2026/06～08 未評估**；觀望區間選擇需避免在同一 Validation 上挑結果 | 固定四次 ±0.04：交易 84.5%、平均毛報酬 **+0.0586%**、後驗 6/7 勝 Always Down；但依更早 Fold 順序選門檻只 **2/7**；扣假設 10bp／每交易後 **−0.0258%**；事後排除 2024/08/07、2025/04/11 優勢消失 | 不要事後挑選或刪除大事件；改研究事前可得的事件指標、預估報酬與交易成本 |
| 2026-11-11 | **E3.0** | 使用老師原本 ZIP 的前日法人淨買超／持股與 TX_OI（不是夜盤），加入 Nasdaq／ΔVIX；比較線性、定向平方、Spline Logistic、淺層 Gradient Boosting | 七段 WF 2023 H1～2026/05；**2026/06～08 已開封 Test 不用來選模** | Global2＋法人 Spline CE **0.686654**、AR **+0.0625%**、4/7 段勝 Always Down；但是 2025/04/08、11、15 對優勢有高度集中，移除三天後相對 Always Down 只多 **+0.0011 個百分點**；加入法人相對不加法人 Spline AR 僅多 **+0.0013 個百分點** | 先確認來源 09:00 前可用性、公開夜盤和融資融券原始檔，再做未見時段的穩健驗證 |
| 2026-11-11 | **E3.2** | 把 E1.4／E1.5／E1.6／E3.0 放到與 E0.1／E2.x 相同已開封 2026/06～08 的 **64 日**；只訓練到 2026/05；保持固定原模型設定 | **3,200 股票日不是完整 84 日 4,200 筆 Phase1**；結果僅描述性，不用來調參 | E1.5 四特徵四次 **+0.0319%**、E3.0 Spline＋法人 **+0.0286%**、Always Down **−0.0548%**、E0.1 昨天方向 **+0.1411%**；Global2 四次的優勢全來自 **6/8**，Spline＋法人改善 94.4% 也來自該日 | 記錄極端事件依賴；不可用已開封的 64 日選新模型或策略 |
| 2026-11-11 | **E0.4** | 以固定 Seed 在相同已開封的 2026/06～08 64 日 × 50 支進行 10 萬次隨機方向模擬；每股日獨立亂猜與每天 50 家同向亂猜 | 沒有訓練、沒有選參，模擬亂數分布而非未來績效 CI | 兩種方法隨機 AR 平均都約 0%；95% 區間分別 **[−0.1014%, +0.1006%]** 與 **[−0.2979%, +0.2992%]**；超過 E0.1 +0.1411% 比率 **0.309%／17.971%** | 同日股票共變讓亂猜的 AR 方差膨脹；需真正未見日期驗證 E0.1 |
| 2026-11-11 | **E4.0** | 從機率分類改成直接預測盤中報酬率再取 sign；E1.4／E3.0 基準＋Ridge、Huber、Spline Ridge、LightGBM/HGB 回歸，2／9／14 特徵固定對照 | 七段 expanding WF 到 2026/05，**已開封 2026/06～08 不用於選模型** | 14 特徵 Huber-LightGBM 平均 AR **+0.0785%**，**6/7** 段勝 Always Down +0.0425%；相比原 Spline Logistic＋法人 +0.0625% 有增益，但 Bootstrap vs Down **[−0.0023,+0.0792] 個百分點**仍含零；Accuracy 約 53.18% 低於分類模型但 AR 高 | 可能更接近 AR 目標；精確預測報酬仍困難，下一步市場／個股分層與未見資料驗證 |
