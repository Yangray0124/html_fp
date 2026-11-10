# 課程來源索引與正確讀法

更新日期：2026-11-10（Asia/Taipei）

此 Repository 用來協助 NTU 2026 Fall Machine Learning Final Project 的研究與新聊天室銜接。**本頁會區分「老師提供的規定」與「我們自行決定的實驗流程」。**

## 原始文件（原件應保存在個人受控位置）

| 原始檔案 | 內容與優先順序 | GitHub 可讀參考 |
|---|---|---|
| `final.pdf`（4 頁，2026-10-24 發布） | 正式 Final Project 規定。**涉及時程、檔案格式與評分時，以此為準** | [完整擷取文字](course_references/final_extracted.txt) |
| `Financial_Prediction_with_SDAI_Motivation.pdf`（26 頁） | 教學動機、欄位解釋、模型架構建議、Leakage／Walk-Forward 概念 | [完整擷取文字](course_references/SDAI_motivation_extracted.txt) |
| `fin_pred_data.zip`（100 支股票資料 + 全球市場資料 + info.json） | 課程限制使用的原始歷史資料。**目前並未將原始 ZIP 上傳 GitHub** | [結構與 SHA-256](DATA_MANIFEST.md) |
| `sample_submission.csv`（本聊天室上傳） | 一份特定日期的 Phase 2 提交範例，日期欄會因 session 不同而改變 | [提交格式摘要](#提交格式) |

文字擷取檔不是 PDF 原件，不包含所有圖片、表格位置、圖表與頁面設計。若要解讀圖片或逐頁對照，請在新聊天室重新提供原始 PDF，或從本機來源檔開啟。

## 正式 Final Project 的核心規定（來自 final.pdf）

- 目標：預測**指定 50 支台股當天的還原收盤價是否高於還原開盤價**，不是當天收盤相對昨天收盤漲跌。上漲記 1；其他記 0。
- Phase 1 靜態：2026-06-01～2026-09-30 共 **84 個指定交易日**，每支股票每天一筆，共 **4,200 筆**。截止 **2026-12-24 23:59（UTC+8）**。可多次提交，接受的最佳分數計入排行榜。
- Phase 2 動態：每個交易日以當天範本提交 50 個 0/1，於**當天 09:00（UTC+8）前**送出；同一 session **最後一份有效**提交計分。正式計分期間為 **2026-11-16～2026-12-24** 規定的競賽交易日。競賽日沒交會自動全部預測 0。
- 分數：當日實際盤中報酬 `r=(adj_close-adj_open)/adj_open`，預測貢獻 `(2*yhat-1)*r`，提交平均分數 `AR=mean(contribution)`。Phase 1 的 N=4200，Phase 2 每天 N=50。
- 報告：至少研究四種有意義差別的 ML **approaches**，詳細說明方法、參數、評估、效率、穩定性、可解釋性及選擇理由；最長七頁 A4；截止 **2026-12-30 13:00（UTC+8）**。老師對 approach 的定義含 preprocessing / postprocessing pipeline，不只模型家族，但過於相似仍可能被質疑。
- 原始碼：不要求同時繳交，但須保留到 **2027-01-31 23:59（UTC+8）**。
- Grade 1920：Phase 1 120、Phase 2 360、報告 1440。

### 提交格式

官方要求遵循**當期網站提供**的 `sample_submission.csv`，股票 ID、順序、日期表頭都不可自行變更。Phase 1 為股票 ID + 84 日期欄；Phase 2 為股票 ID + 1 個當天日期欄。每筆只能填入 0 或 1，且不得缺、重複、增減股票。**別拿某天的範本直接當未來所有天的範本。**

## 老師 SDAI 說明簡報的重點

- 資料集涵蓋 2020～2026、台股市值前 100 檔，只預測指定前 50 檔。
- 個股資料包含還原 OHLC、成交量、法人買賣超、RSI、SMA、MACD、ATR、Bollinger Bands；全球資料包含 Nasdaq、S&P 500、VIX、台灣加權指數、韓國 KOSPI、期貨外資未平倉等。
- 特別警告 Data Leakage：未來資訊混入特徵、Survivorship Bias、在 Train 以外的資料計算 Normalize、隨機切時間序列、預先用測試資訊挑選特徵。
- 推薦 Walk-Forward：用過去 Train → 後續 Validation → 固定模型 → 未見未來資料評估 → 持續更新。
- **簡報的部分早期時程與正式 final.pdf 不完全相同，正式競賽細節依 final.pdf。**

## 資料與權限

課堂 SDAI PDF 原文規定：**不可把資料集分享給未修課人士，也不可用於本競賽以外的任務**。原始檔案只限有正當權限的使用者；GitHub Private 降低公開曝光，不是零洩漏或授權豁免。注意 Repository collaborators、GitHub Apps、外部備份、Git history 及 Token。不要把密碼或 Live Data 憑證提交到 Git。

完整研究進度與後續聊天索引：[PROJECT_CONTEXT.md](PROJECT_CONTEXT.md)。
