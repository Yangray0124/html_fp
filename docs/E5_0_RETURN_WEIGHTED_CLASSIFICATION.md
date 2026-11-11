# E5.0 — Return-Weighted Classification：讓錯誤懲罰與真實報酬幅度成比例

日期：2026-11-11。**實際使用老師 `fin_pred_data.zip` 執行 42 次 LightGBM Fit**：六組實驗 × 七段 Expanding Walk-Forward 2023H1～2026/05。這份報告是研究記錄，並非正式 Phase 2 新一日的提交模型。

## 動機與數學意義

老師的 Signed AR 是 `mean((2 * predicted_up - 1) * realized_intraday_return)`。一般 Binary Cross Entropy (BCE) 只看 0/1 標籤，沒有直接考慮報酬幅度。E5.0 以 **Train Fold** 已實現的 `|r|` 作 `sample_weight`：讓大幅漲跌的分類錯誤在訓練時更重要。

對輸入 x 的理想無限制分類器，`|r|` 加權 BCE 最佳輸出為 `q(x)=E[|r|*1(r>0)|x]/E[|r||x]`。因此 `q>0.5` 等價於 `E[r|x]>0` 的理想 Signed AR 判斷。**這個 q 不是一般意義的 P(上漲)。** 對權重加上 95/99 百分位裁剪、或用 `sqrt(|r|)`，則不再與理想 AR 決策完全等價。

## 執行條件及防止洩漏

相同資料：原 `fin_pred_data.zip`、E4.0 的 **14 個** Global/前日個股/前日法人/前日技術指標，原始來源資訊截至 2026/05 共 **77,674 個**有標籤股票日。七段時序 Fold 的 Train 都早於 Validation；所有補值 Median 只在 Fold 的 Train Fit；**Sample Weight 的漲跌幅與 95/99 分位數只由 Train Label 計算，Validation 真實報酬僅用於最後評分**。

固定 LightGBM：120 棵、max_depth 3、7 leaves、min_child_samples 250、learning_rate .04、reg_lambda 100、colsample_bytree .8、seed 42，與 E4.0 保持一致。將 `|r|` 權重縮放為每個 Train Fold **平均 1**，避免正則化相對梯度的尺度被無意間改變。輸出加權分數以 0.5 判 UP/DOWN，沒有在測試集事後調門檻。

E4.0 Huber 回歸使用一樣的 14 特徵、相同樹參數重新 Fit 作基準（七段平均 `0.0007848656806206066`，與既有 E4 結果完全吻合）。**截至 2026/06～09 的完整 84 日答案先前已開封；此 84 日從未放入模型訓練，但也不得稱為完全未見 Test。** 美國指數原始 09:00 發布時間與所有假日仍需正式稽核。

## 七段 Walk-Forward 結果

| 版本 | 七段等權 Signed AR | 勝 Always Down | Accuracy | 平均 UP 比例 |
|---|---:|---:|---:|---:|
| Always Down | +0.0425% | — | — | 0% |
| **一般 LightGBM BCE** | +0.0392% | 3/7 | 55.38% | 5.60% |
| `|r|` 加權 BCE | +0.0612% | 5/7 | 51.57% | 47.50% |
| `min(|r|, Train P95)` 加權 BCE | +0.0630% | 5/7 | 51.55% | 46.40% |
| **`min(|r|, Train P99)` 加權 BCE** | **+0.0674%** | **5/7** | 51.65% | 47.73% |
| `sqrt(|r|)` 加權 BCE | +0.0654% | 5/7 | 52.08% | 43.59% |
| **E4.0 Huber 回歸** | **+0.0785%** | **6/7** | 53.18% | 32.98% |

全 819 個不同歷史交易日，共 40,939 個驗證股票日；AR 是先算每段 Mean，再將七段等權平均，不是累積複利。七段詳細見 [period_AR_percent.csv](../results/E5.0/period_AR_percent.csv)。所有變體見 [summary.csv](../results/E5.0/summary.csv)。

普通 BCE 幾乎全預測 DOWN（只對 5.6% 的股日預測 UP）。使用 `|r|` 權重後，UP 占比上升到約 47.5%。這種大幅的**模型行為改變**同時降低了 Accuracy：對 Signed AR 而言並非必然壞事，但表示市場狀態變動的風險增大。

## 已開封的完整 84 天（6～9 月）事後檢查

不拿 84 天的標籤訓練、決定權重或門檻，直接以截至 2026/05 的 77,674 筆資料固定訓練一次，測 84 日×50 股＝4,200 筆的 Signed AR：

| 版本 | 已開封 84 日 Signed AR | 預測 UP 筆數 | Accuracy |
|---|---:|---:|---:|
| Always Down | −0.0204% | 0 | — |
| 普通 BCE | +0.0333% | 104 | 53.26% |
| `|r|` 加權 | −0.0342% | 1,701 | 49.95% |
| 限幅 P95 加權 | +0.0017% | 1,397 | 50.76% |
| 限幅 P99 加權 | −0.0256% | 1,599 | 50.00% |
| `sqrt(|r|)` 加權 | +0.0304% | 1,200 | 51.88% |
| **E4.0 Huber 回歸** | **+0.0751%** | 601 | 53.19% |

結果見 [opened_84day_descriptive_NOT_for_tuning.csv](../results/E5.0/opened_84day_descriptive_NOT_for_tuning.csv)。

**關鍵：在舊七段驗證看來改善的加權分類，沒有在 2026/06～09 複製這種改善。** 原 E4.0 Huber 回歸仍有相對較好的歷史表現。因為這段 84 日已被我們反覆分析，僅能當描述性健全性檢查，不能根據它選 sqrt 的新版本並宣稱獨立泛化。

## 統計及事件敏感度

以 7 Fold 每段**連續五個交易日的 circular moving-block bootstrap** 3,000 次（同一天 50 股先平均）做探索性 paired AR 比較，結果的單位是 **AR 百分點（pp）**：

- P99 限幅加權 vs 普通 BCE：平均 +0.02816 pp，95% 區間 **[−0.01528, +0.07749] pp**。
- P99 限幅加權 vs Huber 回歸：平均 −0.01109 pp，95% 區間 **[−0.04090, +0.01742] pp**。
- P99 限幅加權 vs Always Down：平均 +0.02489 pp，95% 區間 **[−0.02456, +0.07201] pp**。

所有區間都包含 0、未校正模型選擇偏差。完整選定比較：[bootstrap_selected.csv](../results/E5.0/bootstrap_selected.csv)。

前面已研究的 2024/08/07、2025/04/08、11、15 等極端日，若只在**評估時**事後略過（不是刪除訓練資料），P99 加權 BCE 的七段 AR 約 **+0.0640%**、Always Down +0.0561%（4/7 段勝出），Huber 約 +0.0770%（5/7 段勝出）。不能事後挑事件日當交易規則。

## 目前結論及下一步

**E5.0 在訓練目標上有清晰數學動機，也實際改善了七段平均分類 AR；但 84 天事後穩健性檢查不支持它取代 E4.0。** 優先保留 E4.0 作為目前研究基準，E5.0 作為參照模型。未來若發展 E5.1（市場＋個股雙模型），應嚴格沿用事前資料切分與真正未見日期。

可重跑的程式：[experiments/e5_0_return_weighted_classification.py](../experiments/e5_0_return_weighted_classification.py)；執行 `python experiments/e5_0_return_weighted_classification.py --zip fin_pred_data.zip`。程式會額外輸出完整 Fold metrics、逐日聚合與 3,000 次 Bootstrap；原始課程 ZIP 不上傳 GitHub。
