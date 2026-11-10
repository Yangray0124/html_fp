# Financial Prediction — NTU ML 2026

透過歷史台股、美股與技術指標，預測指定 **50 支台股在某交易日的收盤價是否高於開盤價**。這個儲存庫記錄可重現的 ML 實驗、訓練曲線和研究日誌；目前僅包含離線回測，**還沒有建立 Phase 2 正式的每日自動提交流程**。

## 最新結果（2026-11-10）

<details open><summary><strong>目前進度：Logistic Regression Baselines</strong></summary>

**實驗 E1.1 的 Validation Cross Entropy 在 Epoch 13 最低**，第 25 輪停止後回復到第 13 輪權重。但它在 Test 期間約 **99% 預測下跌**；兩個 Logistic Regression 實驗的 Test AR 都沒有超越「全部預測下跌」。因此這只是有效的開發起點，還沒有找到可靠的市場優勢。

</details>

| ID | 方法 | 選擇方式 | Validation AR | Test Accuracy | Test AR | Test 預測上漲比例 |
|---|---|---|---:|---:|---:|---:|
| E0.0 | Always Down（對照） | 固定 0 | +0.0154% | 57.43% | **+0.0715%** | 0.00% |
| E1.0 | Logistic Regression（sklearn） | 預設收斂 | +0.1026% | 57.19% | +0.0647% | 1.47% |
| E1.1 | Logistic Regression（Mini-batch + Early Stopping） | 最低 Validation CE | +0.1016% | 57.35% | +0.0680% | 0.96% |

> 以上來自 **2025 下半年本地 Test**，非平台的 Phase 1/2 Leaderboard。AR 是老師的模擬報酬指標，未扣交易成本。數值從 `results/` 中的聚合實驗資料產生。

![不同實驗的 AR 比較](results/comparison_ar.svg)

## 訓練趨勢（E1.1）

每一個 Epoch：將 2020～2024 全部 Training Samples 看過一輪（Mini-batch Size 512，約 119 次參數更新），再用 **沒有參與訓練的 2025 上半年**計算 Validation 指標，保存 Validation CE 最佳的 `w`。

![E1.1 train vs validation loss](results/E1.1/loss_curve.svg)

![E1.1 validation AR by epoch](results/E1.1/validation_ar_curve.svg)

![E1.1 predicted up rate](results/E1.1/predicted_up_curve.svg)

Loss、AR、預測方向比例是**三個不同指標**：Validation CE 最低不一定代表 AR 最高。如果模型幾乎固定預測同一個類別，Accuracy 也可能看似不錯。

## Repository structure

```text
html_fp/
├── README.md                          # 最新實驗、趨勢圖、最下方的研究日記
├── requirements.txt                   # Python 相依套件
├── .gitignore                         # 阻擋課程資料、金鑰、逐股真實標籤
├── data/README.md                     # 本地資料使用說明（不包含資料集）
├── docs/methodology.md                # 時間切分、11 個特徵、避免 leakage
├── experiments/
│   ├── e1_0_logistic_baseline.py      # E1.0 sklearn Logistic Regression
│   └── e1_1_logistic_early_stopping.py # E1.1 Mini-batch + Early Stopping
├── scripts/plot_comparison.py         # 由聚合數值重繪比較圖
└── results/
    ├── comparison_ar.svg
    ├── E1.0/                           # 設定、權重、Train/Val/Test 聚合表
    └── E1.1/                           # 設定、Epoch 紀錄、最佳 w、三張 SVG 曲線
```

## 如何重跑

下載課程提供的 `fin_pred_data.zip`，放在**本機**（不進 Git），在專案根目錄執行：

```bash
python -m pip install -r requirements.txt
python experiments/e1_0_logistic_baseline.py --zip /path/to/fin_pred_data.zip
python experiments/e1_1_logistic_early_stopping.py --zip /path/to/fin_pred_data.zip
python scripts/plot_comparison.py
```

E1.1 可透過 `--epochs`, `--batch-size`, `--learning-rate`, `--l2`, `--patience`, `--seed` 修改訓練設定。預設會在 `results/E1.1/` 輸出每一輪的記錄、曲線與最終評估。

**資料安全：** 課程的 ZIP、逐股真實答案、提交 CSV、Live Training 的 Token 都不應上傳到 GitHub。請勿把公開或私人倉庫視為課程授權之外可共享資料的途徑。

## 實驗設計與下一步

目前對 **同一批 50 支股票** 合併訓練一個模型。每列是「某支股票 × 某交易日」，預測日 `t` 只能使用 `t` 之前已取得的資料。資料依時間切成 2020～2024 Train、2025 上半年 Validation、2025 下半年 Test；詳見 [方法與限制](docs/methodology.md)。

接下來最有價值的研究，是改善模型幾乎全部預測下跌的問題、比較新增美股資訊的邊際貢獻，並建立真正遵守當日 **09:00（台北）**資訊可得性的 Walk-Forward 評估。正式競賽的資料對齊與提交流程仍需另行驗證。

## 實驗編號規則

使用 `E主版.次版`：例如 `E1.0`、`E1.1`。

**主版 +1**：研究方向／模型家族／資料與目標定義有重大改變（如 Logistic Regression → Tree Models，或建立全新的動態訓練框架）。**次版 +1**：沿用同一主方法，調整特徵、訓練策略、超參數或修正驗證流程。新增實驗時，將結果圖表放到 `results/E主版.次版/`，在上方表格加入摘要，並於 README 最後的日記新增一列。

## 實驗日記（依時間排序；新實驗加在最下面）

| 日期 | 實驗編號 | 更動細節 | 選模標準 | 結果與觀察 | 後續工作 |
|---|---|---|---|---|---|
| 2026-11-10 | **E0.0** | 新增 Always Down 對照，不需要訓練；相同 2025 資料切分 | 無 | Test AR **+0.0715%**；Test Accuracy **57.43%** | 讓所有後續 ML 模型至少和簡單策略比較 |
| 2026-11-10 | **E1.0** | 11 個 lagged 特徵；50 支股票合併；Median Imputer + StandardScaler + sklearn Logistic Regression | 預設求解收斂，未調參 | Test AR **+0.0647%**，Accuracy **57.19%**，Up 1.47% | 檢查模型是否陷入多數類別策略 |
| 2026-11-10 | **E1.1** | 改成 Mini-batch Gradient Descent（512）、LR 0.05、L2 0.001、Seed 42；每輪監測 Validation CE；Patience 12，回復最佳 `w` | **Validation CE 最小** | Best Epoch **13/25**，Val CE **0.685201**，Test AR **+0.0680%**，Up 0.96%；仍低於 Always Down | 比較 AR-based 選模、特徵消融和 Walk-Forward（新實驗再另編號） |