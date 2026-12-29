# 台股盤中漲跌預測｜NTU ML 2026

每天台灣時間 09:00 前，預測指定的 50 支台股當天收盤價是否高於開盤價。預測上漲填 `1`，其餘填 `0`。猜對得盤中漲跌幅的絕對值，猜錯扣同樣的幅度，平盤計零分。每日分數（AR）取 50 支股票的平均。

## E7.7 最終方法與結果

**整合全組報告請從[撰稿指南](report/README.md)開始** · [一頁摘要](report/team_summary.pdf) · [可直接匯入的 LaTeX 段落](report/team_section.tex) · [跨階段比較表](report/team_metrics.csv)

**[個人報告 PDF](report/E7.7_Phase1.pdf)** · [LaTeX 與 Overleaf](report/README.md) · [模型圖解與 11/25 案例](results/E7.7/competition/README.md)

C 用 63 項特徵做時間加權分組嶺迴歸。D 加入 7 項台指期夜盤特徵。兩版每天重新訓練，以預測報酬的正負決定方向。

| 想了解的問題 | 實驗與結果 |
|---|---|
| Phase 1 的 84 天會選出哪組參數？ | [驗證方法與圖表](results/E7.7/validation/README.md) · [180 組驗證排名](results/E7.7/validation/validation.csv) |
| 180 組參數在 29 天競賽期間表現如何？ | [回放分析與重跑方式](results/E7.7/grid29/README.md) · [完整排名 CSV](results/E7.7/grid29/ranking.csv) |
| 原參賽版和 Phase 1 選出的 C、D 差多少？ | [逐日比較圖](results/E7.7/grid29/scores.png) · [逐日分差 CSV](results/E7.7/grid29/comparison.csv) |

以 **Phase 1（2026/06/01～09/30）的平均每日 AR** 選參數，第一名是 D（λ = 2、ρ = 0.01），日均 **+0.01225%**。固定參數後，Phase 2 回放累計 **+21.9296%**，比原版 D 的 +20.2666% 高 1.6630 個百分點。這是事後重建，兩段結果都已看過，無法當作獨立測試或官方提交成績。

下載 [180 組互動排名](results/E7.7/grid29/grid29.html) 或 [三版本比較](results/E7.7/grid29/three.html) 後，用瀏覽器離線開啟即可。

## 逐日預測與夜盤實驗（E6～E7.7）

[E6.0](docs/E6_0_DAILY_ONLINE.md) 每天用截至前一交易日的資料重新訓練。後續的 [模型 C](docs/E7_1_GROUPED_RIDGE.md) 採用 63 項特徵做分組嶺迴歸，給近期樣本較高權重。[模型 D](docs/E7_2_FREE_PUBLIC_FUTURES.md) 再加入 7 項台指期夜盤特徵。

2026/09/01～11/12 共 48 個開發日。E7.2 的 C、D 採用相同的美股資料截止規則。

| 方法 | 平均每日 AR | 方向正確率 | 正分天數 |
| --- | ---: | ---: | ---: |
| E6.0 混合特徵嶺迴歸 | +0.2700% | 54.00% | 27/48 |
| E6.0 報酬加權分類 | +0.2654% | 53.79% | 31/48 |
| E6.0 Huber-LightGBM | +0.2649% | 55.33% | 25/48 |
| E7.2 模型 C | +0.1990% | 52.88% | 28/48 |
| E7.2 模型 D | +0.2439% | 54.00% | 30/48 |

D 平均領先 C **0.0449 個百分點**，但只贏了 21 天，且 11/6 單日的改善超過全期淨增益。這批結果尚不足以證明夜盤能穩定改善預測。[實驗總表](results/E7.2/summary.csv) · [逐日勝負分析](results/E7.2/gain_concentration.json)

[E7.7](docs/E7_7_US2_ALIGNMENT_NOV18.md) 將 NASDAQ 與 S&P 500 對齊至台股盤前已公布的美股收盤資料。上表沿用調整前的版本。[C／D 方法簡報](presentations/CD_method/) · [盤前產檔與回放紀錄](results/E7.7/)

## Phase 2 競賽

2026/11/16～12/24 共 29 個競賽日。事後重算每日分數加總，全填 `0` 為 **+18.7366%**，沿用前一交易日方向為 **−1.7171%**。本庫保留至 12/1 的部分盤前紀錄，隊伍正式成績以平台最後有效提交或自動補零紀錄為準。

## 重跑歷史回測（E4.0、E5.0）

2023/01～2026/05 分七段驗證，每段只用更早的資料訓練。七段等權平均 AR 為 [E4.0 Huber 回歸](docs/E4_0_RETURN_REGRESSION.md) **+0.0785%**、[E5.0 報酬加權分類](docs/E5_0_RETURN_WEIGHTED_CLASSIFICATION.md) **+0.0674%**（權重上限取訓練集第 99 百分位）。[逐段結果](results/E5.0/period_AR_percent.csv)

將[課程訓練檔](docs/DATA_MANIFEST.md) `fin_pred_data.zip` 放在專案根目錄後執行。重跑結果寫入本機目錄，保留原始實驗表。

```bash
python -m pip install -r requirements.txt
python experiments/e4_0_return_regression.py --zip fin_pred_data.zip --outdir data/live/E4.0
python experiments/e5_0_return_weighted_classification.py --zip fin_pred_data.zip --outdir data/live/E5.0
```

E6、E7 另需對應日期的課程快照，D 還需要台指期夜盤歷史資料。原始行情、逐股預測、提交檔與憑證請留在本機。

[實驗程式](experiments/) · [結果與圖表](results/) · [研究紀錄](docs/PROJECT_CONTEXT.md) · [歷次實驗日記](https://github.com/Yangray0124/html_fp/blob/7f3b0c0ddc7bf6ffcbf6c0bc1fa00ba023f207b0/README.md#diary)
