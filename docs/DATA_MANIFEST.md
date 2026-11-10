# Data Manifest — User-provided course archive

最後檢查：2026-11-10（Asia/Taipei）。這份檔案只紀錄**結構、版本、授權邊界**，不存放課程逐股原始資料。

## 來源檔案與檔案完整性

| 檔案名稱 | Bytes | SHA-256 |
|---|---:|---|
| `fin_pred_data.zip` | 18,278,354 | `7433b27103107c630e293708a7ca4b7bfcec524e91ea6dc5be3e9b7d885b90e2` |
| `final.pdf` | 58,739 | `e102f4c225193aea2ab9234ede0d2a80d856a093353437898649a5d7dbbf4810` |
| `Financial_Prediction_with_SDAI_Motivation.pdf` | 1,215,877 | `b19c105e6eaa772e9d916187cde0204d931fcacbe5680d571571b5093656bb41` |
| `sample_submission.csv`（此對話提供） | 418 | `f11537ade2f987e3eb9ba9df2e74a5fbbd8f3fac582f38cff8da07ec114a118a` |

## 已驗證 ZIP 結構

```text
fin_pred_data.zip
└── data/
    ├── info.json                      # Top50@Y (50 IDs), Top100@Y
    ├── global/global_data.csv         # 全球市場，每一交易日
    └── market/{stock_id}.csv          # 共 100 份個股 CSV
```

ZIP 共 102 個檔案；股票資料起於 **2020-01-02**，至 **2026-08-31**；全球資料約起於 **2020-01-03**，至 **2026-08-31**。因各股票停牌／缺值／日期差異，務必由程式實際查每個股票日期。

個股 CSV（以 2330.csv 檢查）共有 21 欄：

`date`, `etl:adj_close`, `etl:adj_open`, `etl:adj_high`, `etl:adj_low`, `price:成交筆數`, `price:成交金額`, `price:成交股數`, `foreign_investors_shareholding:全體外資及陸資持股比率`, `institutional_investors_trading_summary:外陸資買賣超股數(不含外資自營商)`, `institutional_investors_trading_summary:投信買賣超股數`, `institutional_investors_trading_summary:自營商買賣超股數(自行買賣)`, `institutional_investors_trading_summary:自營商買賣超股數(避險)`, `RSI`, `SMA`, `MACD`, `ATR`, `BBANDS_upper`, `BBANDS_mid`, `BBANDS_lower`, `y`.

全球欄位：`date`, `^VIX`, `^IXIC`, `^GSPC`, `^TWII`, `^KS11`, `TX_OI`。

**重要：** ZIP 已含 2026/06～08 月的真實標籤 `y` 和 OHLC。若要把它當新的保留測試期間，只能在模型、特徵、正規化、門檻、選模流程已固定後，用來評估；絕不可把這段區間的 `y`、當日 OHLC 當成當天預測輸入。ZIP **沒有** 2026/09 的完整交易資料，不能聲稱已在本機評估整個 Phase 1。 **狀態更新（2026-11-10）：我們已在 E0.1／E0.2 固定規則後，依使用者要求查看 2026/06～08 共 64 個交易日、3,200 筆股票資料的真實測試結果；因此這段期間已不再是未查看的 pristine Test，不可再用於後續模型選擇而聲稱是全新獨立測試。** 詳細數據：[E0.2](../results/E0.2/period_metrics.csv)。

## 本機放檔案的位置

```text
html_fp/
├── fin_pred_data.zip                       # 私人本機，不要預設 git push
├── course_inputs/
│   ├── final.pdf
│   ├── Financial_Prediction_with_SDAI_Motivation.pdf
│   └── sample_submission.csv
├── experiments/
└── docs/
```

程式重跑，例如：`python experiments/e1_3_trigonometric_logistic.py --zip fin_pred_data.zip`。

目前 GitHub 是**研究程式與可重現說明**的工作場所；原始限制性 ZIP、二進位 PDF 原件由學生自行保存在受控儲存位置。GitHub 存的是兩份 PDF 的**抽取文字供搜尋**，不是 PDF 原件。若日後授權與存取條件確認允許將原件放在 Private Repo，仍須審慎設定協作者權限與 App 存取。
