# E7.7｜29 天競賽回放與 180 組參數比較

2026/11/16～12/24 共 29 個交易日。每天只用更早的答案重訓，當天 50 股的平均計分報酬為 AR，累計分數直接相加。名次只比較這 180 組設定。這段行情已經看過，不能用來宣稱獨立測試表現。

| 固定設定（λ，ρ） | [Phase 1 驗證](../validation/README.md)名次 | 回放累計 | 回放名次 |
|---|---:|---:|---:|
| D 含夜盤（2，0.01） | 1 | +21.9296% | 9 |
| C 無夜盤（1，0.01） | 9 | +21.6580% | 13 |
| D 原參賽版（1，0.1） | 19 | +20.2666% | 24 |
| D 回放第一（10，0.01） | 34 | +23.7272% | 1 |

**[180 組互動排名](grid29.html)** · **[三版本互動比較](three.html)**　下載 HTML 後用瀏覽器離線開啟。排名頁可依 Phase 1 名次排序，預設比較驗證第一名與原參賽版。

![Phase 1 選出的 C、D 和原版 D 的累計分數](cumulative.png)

[每日分數圖](scores.png) · [三版逐日分差](comparison.csv) · [完整排名](ranking.csv) · [每日分數](by_day.csv) · [逐日累計](cumulative.csv)

全填 0 累計 +18.7366%，有 54 組超過這項基準。固定 λ、ρ 比較 90 對，C 贏 52 對、D 贏 34 對、平手 4 對。移除 11/23 的分數而維持其餘預測，回放冠軍會降至第 26 名。

![兩種模型在 29 天的累計分數熱力圖](grid.png)

[舊版三模型比較](historical_three.csv) 保留先前依 872 天歷史選出的 C（0.01，10）、D（0.1，10）與原版 D（D0）。排名表的 `rank_84` 是 Phase 1 名次，`rank_872` 和 `rank_48` 僅供歷史對照。

## 重跑

在專案根目錄使用已安裝依賴的 Python 環境。先備妥[驗證資料和彙總表](../validation/README.md)及本機回放包（[檔案雜湊](inputs.json)）。回放包需包含 `data.zip` 和 `ntu_ml_report/` 下的 `phase2_daily.csv`、`tx_night_reconstructed.csv`、`sources/FinMind_TX_20261113_20261224.json`。

```powershell
python -X utf8 scripts/replay_e7_7_grid.py --data "$HOME/Downloads/html_fp/data" --bundle "../html_fp_local_20261227.zip"
python -X utf8 scripts/report_e7_7_grid.py --out results/E7.7/grid29
```

[回放程式](../../../scripts/replay_e7_7_grid.py) 將逐日結果存入本機 `data/live/E7.7_grid_replay/`。[報表程式](../../../scripts/report_e7_7_grid.py) 讀取 180 組分數和驗證排名，產生 CSV、圖表與離線頁面。若有留存盤前檔，會額外核對原版 D。部分行情使用事後快照，隊伍成績仍以平台紀錄為準。
