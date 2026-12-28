# 台股盤中漲跌預測｜NTU ML 2026

每天台灣時間 09:00 前，預測指定的 50 支台股當天收盤價是否高於開盤價。預測上漲填 `1`，其餘填 `0`。每日分數（AR）是 50 支股票的平均計分報酬。猜對方向得漲跌幅的絕對值，猜錯扣同樣的幅度，平盤計零分。

## 歷史實驗

**E4.0 是目前的回測基準。** 它用 14 項個股、法人與市場特徵預測盤中報酬，預測值大於零就填 `1`。E5.0 沿用相同特徵，改做漲跌分類，讓漲跌幅較大的樣本在訓練時占更高權重。

| 方法 | 七段平均 AR | 勝過全填 0 的段數 |
| --- | ---: | ---: |
| 全填 `0` | +0.0425% | — |
| [E4.0 · Huber-LightGBM 回歸](docs/E4_0_RETURN_REGRESSION.md) | **+0.0785%** | **6/7** |
| [E5.0 · 報酬加權分類，權重上限取訓練集第 99 百分位](docs/E5_0_RETURN_WEIGHTED_CLASSIFICATION.md) | +0.0674% | 5/7 |

2023 年 1 月至 2026 年 5 月分成七段，每段只用更早的資料訓練，再將七段分數等權平均。這些期間已用於模型開發。[逐段結果](results/E5.0/period_AR_percent.csv) · [彙總數據](results/E5.0/summary.csv)

## Phase 2 競賽

依方法草稿，模型 C 用 63 項特徵做分組嶺迴歸（Ridge Regression），每天重新訓練，給近期樣本較高權重。模型 D 再加入 7 項台指期夜盤特徵，檢驗隔夜行情能否改善預測。儲存庫缺少 C、D 的原始程式與逐日提交紀錄，尚無法驗證兩者的成績。

2026/11/16 至 12/24 共 29 個競賽日。用課程行情事後重算，全填 `0` 的每日分數加總為 **+18.7366%**，沿用前一交易日方向為 **−1.7171%**。這兩個數字僅供對照，隊伍成績以平台紀錄為準。

## 重跑 E4.0 與 E5.0

將[課程資料](docs/DATA_MANIFEST.md) `fin_pred_data.zip` 放在專案根目錄後執行。原始行情、提交檔與存取憑證請留在本機。

```bash
python -m pip install -r requirements.txt
python experiments/e4_0_return_regression.py --zip fin_pred_data.zip
python experiments/e5_0_return_weighted_classification.py --zip fin_pred_data.zip
```

[實驗程式](experiments/) · [結果與圖表](results/) · [研究紀錄](docs/PROJECT_CONTEXT.md) · [歷次實驗日記](https://github.com/Yangray0124/html_fp/blob/7f3b0c0ddc7bf6ffcbf6c0bc1fa00ba023f207b0/README.md#diary)
