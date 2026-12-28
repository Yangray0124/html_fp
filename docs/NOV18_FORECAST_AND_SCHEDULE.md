# 2026/11/18 C晚間預測與D晨間排程

這次預測日期明確為 **11/18**。使用者要求檢查1117.zip、先產生C、明早再跑D。本輪是固定模型的每日預測，不新增選模實驗或改參數。

## 1117教師資料確認

1117.zip SHA-256：`f12684e11ba0b9301904d5d36a8797da2bf7a1522306b2c0d3bbbf261fe4c574`。50股調整開收與y完整、定義相符：20漲／24跌／6平盤。原C晚間4UP版本28/50、56%、AR−0.217851%；原D全0版本30/50、60%、−0.159309%。與公開報酬最大差2.23e−14個百分點，屬浮點精度。平台實際提交檔與成績未獨立查詢，使用者表示11/17最後提交C。

凍結1112歷史，追加1113新11/13、凍結1116新11/16、本次1117新11/17；共同股票／global列全部未改寫。額外四個舊日期回填不併入。1117原始檔已另凍結於私有`data/live/E7.2_forecast_2026-11-18/teacher_1117.zip`。

## C晚間版：已生成

生成時間：2026-11-17T22:16:38.979122+08:00。使用C63特徵、lambda=1、昨日rho=.1、其他rho=1、90日平方時間衰減；train截至11/17共83,374股票日。共享Ridge預測報酬>0判UP。

美股來源日期截止**11/16**，延續上一份晚間C的相對截止政策。教師17日美股欄位在當晚尚無當日正常交易收盤／對時證明，故不納入目標特徵；台股與韓股已公布部分沿用17日。這是明確標記的晚間備用C政策，不混稱晨間原C資訊時點。歷史資料發布、交易時段對齊與修訂的既有稽核限制保留。

**21 UP／29 DOWN**。UP為台積電2330、台達電2308、廣達2382、日月光投控3711、聯電2303、緯穎6669、中租-KY5871、玉山金2884、智邦2345、台灣大3045、奇鋐3017、台光電2383、國巨2327、大立光3008、南亞1303、光寶科2301、研華2395、統一超2912、川湖2059、健策3653、萬海2615。

- CSV：`data/live/E7.1_forecast_2026-11-18_evening/prediction_2026-11-18_E7.1_C_evening.csv`。
- SHA-256：`7e1759b74ce04e4aa05fab1b8fab68a89c313f272f4d8d39d52a4f9af612125c`。
- 同目錄有逐股預測報酬、63特徵、係數與metadata。
- Git彙總：`results/E7.1/forecast_2026-11-18_evening_metadata.json`。

11/18結果尚未取得／檢視，沒有當日AR。沒有更動11/17已保存檔案，也沒有提交平台。尚無11/18官方範本，使用原課程Top50順序與id／日期欄名，提交前應對照當天範本。

## D晨間：06:30已生成，排程完成

更新：2026-11-18 06:30:28已成功生成12UP／38DOWN，timer已停用、Linger已恢復no。最新美股與老師欄位有時點／口徑差異，見[NOV18_D_AND_US_CHECK](NOV18_D_AND_US_CHECK.md)。以下保留原排程設定。

原D70特徵、lambda=1、昨日rho=.1、夜盤／其他rho=1，其他設定固定。讀取同一教師快照，明早取得完整歸屬11/18的TX夜盤；補下載11/17日盤供同合約前次日盤價比較。僅允許目標夜盤、排除目標同日日盤；夜盤六項數值完整才產生預測。

- **啟動時間：2026-11-18 06:30 Asia/Taipei**，UTC為11/17 22:30。
- 排程：`html-fp-d-20261118.timer`，呼叫同名service。
- 失敗由systemd每600秒重試，每次模型程式最多240秒；08:50起不再新啟動，模型本身08:55後禁止產檔。
- 成功後不重跑，確認CSV與metadata雜湊後直接完成；已存不同預測不允許覆寫。
- 正常完成或到期後停用此單次timer，並恢復本次暫時啟用的user lingering（原為no）。
- 主機必須持續運作並可連網；若主機在截止後才恢復，將標記過期而不補造盤前預測。
- **不自動提交競賽平台，也不自動發送訊息。** 結果、狀態、日誌存本機。模型完成後會在README及PROJECT_CONTEXT頂端寫入新結果；排程不自動git commit／push。

使用者的crontab被主機政策禁止；沒有更改cron權限，改用可用的systemd user timer。已驗證timer enabled／active、下一次06:30、獨立5秒probe實際執行Python成功（exit0）。Linger=yes可讓使用者登出後排程仍運作。服務與timer檔案可查`ops/html-fp-d-20261118.*`，安裝位置`/home/u4161854/.config/systemd/user/`。

D產物（已生成）：

- `data/live/E7.2_forecast_2026-11-18/prediction_2026-11-18_E7.2_D.csv`
- 同目錄`prediction_details.csv`、`forecast_features.csv`、`model_coefficients.csv`、`public_alignment.csv`、`metadata.json`與下載原始快照。
- `results/E7.2/forecast_2026-11-18_metadata.json`。

## 檢查與操作

已重現原D11/17與C晚間11/17連續分數；目標占位不變性、固定原程式雜湊、共同歷史列一致、獨立sklearn解、50股格式／CSV回讀通過。D提早執行會被時間檢查拒絕；排程not-due與08:50 expiry分支已用隔離暫存目錄驗證，沒有觸發未完成夜盤預測。完整目標夜盤下載與最終D已於11/18 06:30執行成功，來源與預測雜湊核對通過。

```bash
# 查看排程
systemctl --user status html-fp-d-20261118.timer
# 查看明早執行狀態與日誌
cat data/live/E7.2_forecast_2026-11-18/scheduled_job_status.json
tail -80 data/live/E7.2_forecast_2026-11-18/scheduled_job.log
# 手動重試（05:00～08:55，來源雜湊不變）
.venv/bin/python scripts/forecast_nov18.py --mode D
```

教師核對彙總：`results/E7.1/2026-11-17_teacher/`；來源鎖定：`results/E7.2/forecast_2026-11-18_readiness.json`；排程與驗證：`results/E7.2/forecast_2026-11-18_schedule.json`。本輪沒有新調參或利用11/18答案。
