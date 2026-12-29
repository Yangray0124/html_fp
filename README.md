# 台股盤中漲跌預測｜NTU ML 2026

**[E7.7 參數驗證與夜盤比較](results/E7.7/validation/README.md)**　比較 180 組設定，檢查依過去資料選出的參數在下一期的表現。

**[E7.7 最終版圖解與 29 天逐日回放](results/E7.7/competition/README.md)**　從 11/25 單日第一名的預測，看模型 D 如何判斷漲跌，以及加入夜盤後的整段表現。

每天台灣時間 09:00 前，預測指定的 50 支台股當天收盤價是否高於開盤價。預測上漲填 `1`，其餘填 `0`。猜對得盤中漲跌幅的絕對值，猜錯扣同樣的幅度，平盤計零分。每日分數（AR）取 50 支股票的平均。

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
