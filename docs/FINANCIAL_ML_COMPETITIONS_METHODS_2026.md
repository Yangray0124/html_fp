# 金融 ML 競賽方法研究：可移植到 NTU 50 股盤中方向預測的清單

日期：2026-11-11。研究目的：參考台灣 AI CUP、Kaggle 真實金融預測競賽、Numerai、Microsoft Qlib 的已公開解法，找出對「台灣時間每個交易日 09:00 前，預測 50 支台股當天 Open-to-Close 收益方向；正式 Signed AR = mean((2*pred_UP-1)*r)」有實驗價值的方法。**下列來源中的排行榜成績、模型設計與標的、頻率、可取得特徵均與本課程不同，不可當成在我們資料集有效的證據。** P0/P1/P2 是研究提案優先順序，不是已得到的回測成績。

## A. 實際競賽及公開一手來源（含適用差異）

| 來源 | 公開解法／方法 | 重要限制 |
|---|---|---|
| [G-Research Crypto Forecasting：主辦方優勝回顧](https://www.gresearch.com/news/wrapping-up-the-g-research-crypto-forecasting-competition/) | 前 3 名都用 **LightGBM**；主辦方說優勝者一致認為**特徵工程比模型換架構影響更大** | 14 種加密貨幣、較短期收益、加權相關係數；**非台股盤中 AR** |
| [Optiver Trading at the Close：1st Place 解法](https://www.kaggle.com/competitions/optiver-trading-at-the-close/discussion/487446) | **CatBoost + GRU + Transformer**，作者於 Validation 選 0.5/0.3/0.2 權重；共 300 特徵；有 online learning / postprocessing；報告每 12 天再訓練 | 交易日尾盤撮合價預測，主要是盤中即時市場資訊；**09:00 前無法使用當天盤中 order book** |
| [Optiver Trading at the Close：參賽者技術分享](https://www.kaggle.com/competitions/optiver-trading-at-the-close/discussion/481600) | **10/30 天 rolling 股別特徵、成交量尺度標準化、同日市場中相對強度** | matched/imbalance order book 欄位沒有對應到我們目前老師 ZIP |
| [Optiver Realized Volatility：1st Place write-up](https://www.kaggle.com/competitions/optiver-realized-volatility-prediction/discussion/274970) | **Nearest-neighbor 市場狀態特徵**、同時段跨股票名次、LightGBM+MLP+1D-CNN blending、時間切分與 drift 診斷 | 目標是波動率而非方向；很多特徵取自高頻交易 |
| [Ubiquant Market Prediction：1st Place](https://www.kaggle.com/competitions/ubiquant-market-prediction/writeups/k-i-y-1st-place-solution-our-betting-strategy) | **LightGBM + TabNet、按相同 time_id 聚合市場特徵、時間切分、資料取樣與模型混合**；明述部分 MLP 因驗證不穩定而排除 | time_id / 匿名特徵和我們不同；time_id 同日平均在我們只能使用事前知道的特徵 |
| [JPX Tokyo Stock Exchange Prediction：排名靠前的公開解法](https://www.kaggle.com/competitions/jpx-tokyo-stock-exchange-prediction/writeups/bigstonks-8th-place-solution) | **每個產業一個 LightGBM Regressor**，預測報酬再橫斷面排序 | JPX 競賽**排名／投組**目標不同；我們每支需輸出絕對 UP/DOWN，不能只做排名 |
| [Jane Street Market Prediction：公開解法](https://www.kaggle.com/c/jane-street-market-prediction/discussion/224348) | **Purged Group Time Series CV、依報酬絕對幅度加權 BCE、多目標分類、supervised autoencoder + MLP、多 Seed ensemble**；作者主動指出 autoencoder 未按 CV fit 有洩漏風險 | 不是主辦方宣稱的一名優勝解法；屬於參賽者公開技術分享 |
| [Jane Street Real-time Market Data：Top4% 公開專案](https://github.com/Sophie-l-l/jane-street-market-prediction) | LightGBM/XGBoost/CatBoost/NN Ensemble，滾動資料與序列推論 | 為參賽者宣稱 Silver / Top4%，非 first-place writeup，原始資料不同 |
| [Microsoft Qlib benchmark](https://github.com/microsoft/qlib/blob/main/examples/benchmarks/README.md) | Alpha158/Alpha360，日頻報酬／相對報酬因子、LightGBM/CatBoost/GRU/LSTM/Transformer 等的統一 benchmark | 其 CSI300 報酬與 IC/RankIC/投組不是我們課程的 Signed AR |
| [Microsoft Qlib dynamic benchmark](https://github.com/microsoft/qlib/blob/main/examples/benchmarks_dynamic/README.md) | **市場 non-stationary、rolling / concept drift adaptation** | 預測 horizon 20 天等設定不同；只能借驗證設計，不直接比較分數 |
| [Numerai：資料與特徵](https://docs.numer.ai/numerai-tournament/data) / [Feature neutralization](https://docs.numer.ai/numerai-tournament/scoring/feature-neutral-correlation) | **相對市場報酬、era 隔離、橫斷面特徵、neutralization、因子曝險控制** | Numerai 目標與我們 AR 不同；純 neutralized signal 可能丟掉我們需要預測的大盤共同方向 |
| [玉山 AI 競技場歷屆賽事](https://esun-ai-challenge.tw/) | 2019「金融商品交易預測」實為客戶未來是否購買金融商品，2024 RAG 金融問答，2025 警示帳戶；可借不平衡資料、逐時特徵工程思維 | **不是**台股開盤到收盤收益預測，不能誤用其排行榜結果 |

另有對我們目標「盤中」最直接的金融研究：[Barardehi 等，2026，Day/Night momentum and reversal](https://academic.oup.com/rfs/article-abstract/39/10/3378/8626980)，把歷史報酬分成**盤中**與**隔夜**，指出兩者的延續/反轉行為可能不同。此研究樣本含美國長期間與其他國際市場，對台股、隔天開盤前預測是否可移植，需要重新驗證。[2026 NY Fed 對 overnight drift 的追蹤](https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/)提醒：即使歷史上有很強的市場異常，2021 年之後也可能消失。

## B. 研究方法優先清單

| 優先 | 方法 | 最小可行實驗（我們如何做） | 借鏡來源 / 風險 |
|---|---|---|---|
| **P0-1** | **依目標報酬幅度加權的二元分類（AR-weighted BCE）** | 在原 E4 14 特徵上用 LightGBM Binary / Logistic，設定 `sample_weight=abs(realized_open_to_close_return)`，比較標準 BCE、Huber 回歸的同七段 out-of-fold AR；同時測 train-only cap 避免極端日壟斷 | Jane Street weight response 解法；**最接近老師 AR**，不得用同日報酬作測試特徵，訓練用 label-derived weight 合法 |
| **P0-2** | **Market + Stock 殘差兩階段回歸** | 第一模型用事前市場資訊預測**當天 50 股平均報酬**，第二模型預測個股偏離市場的報酬；兩者相加再取 sign，且所有預測是 OOF 或 as-of | Numerai relative return / JPX sector；不能拿當天真實市場均值當輸入 |
| **P0-3** | **前日橫斷面相對強弱** | 用 `stock_prev_intraday - mean_50stocks_prev_intraday`、前日量能 percentiles / industry rank、前日法人流量 cross-sectional rank；只使用已完成的日期 | Optiver rolling relative strength、Ubiquant time_id means；優先試已有老師 ZIP 欄位 |
| **P0-4** | **隔夜和盤中訊號分開** | `prev_gap`、`prev_intraday`、過去 5–20 日內隔夜跌／盤中漲的次數、上一日 gap vs US Nasdaq 交互；不能使用今天實際 open | 2026 RFS day/night；我們 E4.1 的「前 3 日漲跌」消融失敗，不代表更有經濟意義的拆解已測 |
| **P0-5** | **市場狀態 Regime** | 以前一晚 NASDAQ、VIX、台指期夜盤（若取得）或過去 20 日日波動決定高波動／一般，再做分組模型或 interaction；驗證狀態規則只依過去資訊 | Qlib dynamic；避免根據已開封 11/10 單日設門檻 |
| **P0-6** | **Rolling / recency-weighted training** | 固定 1 年、2 年、3 年、全部歷史訓練及指數衰退樣本權重；逐日或每 10-20 日更新，不看未來 | Optiver 1st retrain 12 d、Qlib concept drift；要考慮稀有事件樣本被丟掉 |
| **P1-1** | **CatBoost / XGBoost vs Huber-LightGBM** | 使用同一 14 特徵與相同 OOF 評估；CatBoost 可引入事前已知 sector / stock_id，並加限制防過擬合 | Optiver / JPX / Jane Street；模型間績效差不等於穩健差 |
| **P1-2** | **Ensemble / blending** | 對原 E3 Logistic、E4 Huber-LGBM、CatBoost 在 OOF 預測的報酬值做簡單平均或等權；單調不調最佳化複雜權重 | Optiver 1st (CatBoost + GRU + Transformer) 和 Ubiquant；權重必須從更早的資料選，不能在同段調參評分 |
| **P1-3** | **個股產業群模型 / stock-specific calibration** | 全體共用底模，加入 sector 或股票 ID；對產業多樣性採 hierarchical shrinkage，避免某群資料太少 | JPX sector LGBM；50 股的 sector 資料量較小 |
| **P1-4** | **預測不確定性與 Tail 的二階段模型** | 一個模型預測 `P(UP)`，另兩個模型預測 `E[r|r>0]`、`E[-r|r<0]`，再比較 `p*gain-(1-p)*loss` 的 sign；或試量化回歸估計上下界 | Jane Street multiple targets / JPX uncertainty 案例；樣本稀疏時正負幅度條件回歸難 |
| **P1-5** | **多個損失函數的目標消融** | Ordinary square、Huber、MAE、Quantile、`|r|`-weighted BCE、custom differentiable soft-AR proxy；在相同 14 特徵固定 fold 做比較 | Jane Street weighted action / Optiver CatBoost；多重比較需要新的完全未見期間檢驗 |
| **P1-6** | **Nearest-neighbor 市場日 / market analogues** | 對過去日期前晚美股、VIX、台股過去 5 日總報酬/vol 建立最近相似日，聚合對應隔日盤中真實報酬作額外特徵；必須只從 train 日期選鄰居 | Optiver realized volatility Nearest Neighbors；高維距離會失效 |
| **P2-1** | **GRU / LSTM 5–30 日股票序列** | stock-by-day 輸入過去已知 20 日日頻 14 特徵，輸出預測 r；嚴格以日期 Group CV，與 LightGBM 比 | Optiver winner / Qlib；日頻資料相對有限，容易過擬合 |
| **P2-2** | **跨 50 支股票 Attention / Transformer** | 每日 50 tokens，各股票 pre-open features，預測 50 個 `r_hat`，訓練只用歷史日期；per-day mask 不允許未來欄位 | Optiver winner across stocks Transformer；需大量資料和嚴格 time split |
| **P2-3** | **Supervised autoencoder / TabNet** | 用全部 14 特徵訓練 encoder＋回歸，僅可在**每個 CV 訓練折內**fit encoder，防止 validation leakage | Jane Street AE / Ubiquant TabNet；小資料集效益不保證 |
| **暫不做** | 當日 Order Book Imbalance、當日開盤量、當日實際 Gap；以實現報酬分組再回測 | 這些特徵在台灣 09:00 **以前拿不到當日真值**；即使別的競賽非常有效也會導致 leakage | Optiver 尾盤任務可以用當天掛單資訊，但我們 09:00 前提交不能照搬 |

### 非常重要：一個比 Huber Regression 更直接對 AR 的分類目標

令 `r` 是實際盤中報酬，`y=1[r>0]`。如果預測錯，對當筆 Signed AR 的最佳判斷誤差可以寫成**以報酬絕對幅度作權重的 0/1 分類損失**：`L=abs(r)*1[pred != y]`。從有條件的期望損失出發，選擇 UP 的條件是 `E[r^+|x] > E[(-r)^+|x]`，等價於 `E[r|x]>0`。若使用 `abs(r)` 權重的 Binary Cross Entropy，無限制理想模型的 0.5 最佳判斷也會服從相同條件（因為 q_opt = E[abs(r)*1[r>0]|x]/E[abs(r)|x]）。**這是一個由課程 AR 公式導出的研究提案，不是外部來源聲稱對 NTU 已經驗證成功。** Jane Street 公開解法提供了按報酬絕對幅度加權 action label 的實務先例。可以從 capped `abs(r)` 權重消融，以免少數極端日支配訓練，但 cap 會讓目標不再精確等價官方 AR。

### 建議試驗順序、數據紀律

第一梯次只做 **P0-1 加權 BCE、P0-2 market+stock、P0-3 前日橫斷面排名**，固定前述 14 個 E4 特徵、沿用既有七段 expanding WF，加入 day-level AR variance、fold win vs Always Down、delta vs E4.0、日期區塊 bootstrap 和 extreme-day ablation。此七段開發期已反覆看過，**不能因比較眾多新方法就把最好者當真正未見 Test**。對 Phase 1 的 2026 Jun–Sep 84 天答案現已看過，這些日期也不能用來調參或宣稱 pristine Test。Phase 2 只用各日 09:00 前真正已公布的特徵，確認 ZIP 中 `-1` placeholder、全球市場時區對齊與缺漏值處理；禁止把今天真實開盤／收盤／法人當天數字送入模型。

第二梯次考慮 **P0-4 day-night** 與 **P0-5 regime** 及 **P0-6 recency**。第三梯次才是額外大型模型與 Ensemble。評估時永遠保留簡單 baseline（Always Down、Yesterday Sign、原 E3 Logistic、E4 Huber-LGBM），在相同日期內比較才有意義。
