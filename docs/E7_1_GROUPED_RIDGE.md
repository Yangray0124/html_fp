# E7.1 — 昨日特徵與分組 Ridge 正則化

依使用者要求實測 A／B／C 與不同 rho。所有結果均是已開封的開發驗證；本次沒有訓練 Elastic Net 或加入外部資料。

期間 2026/09/01～11/12，48 個有效日期；每策略每日 50 股。4 個 lambda ×（A + 6 個全特徵 rho）= 28 組，完成 1344 次逐日重訓。初始 train 截至 8/31；每天只用日期 < t 的資料訓練，下一天才加入 t 的結果。

A 使用 **20 個昨日結果特徵**；B/C 使用 **63 個特徵**。B 是 rho=1；C 的 rho<1 降低昨日組懲罰，rho>1 加強昨日組懲罰。C 與 B 的特徵、補值、標準化、截斷、樣本和權重均相同，僅 penalty 不同。

## 方法

- 目標：100 × 當日還原收盤／還原開盤報酬；預測 >0 記 1，否則 0。
- 目標函數：加權平均平方誤差 + lambda × [rho × 昨日組係數平方和 + 其他組係數平方和]，截距不懲罰。
- lambda 固定網格 0.001、0.01、0.1、1；rho 固定網格 0.1、0.25、0.5、1、2、4。與 E6 sklearn alpha 的單位不同：本次 alpha=lambda×sum(weights)。
- 時間權重 (1+日曆距離/90)^(-2)，訓練平均值正規化為 1。訓練中位數補值、加權均值／標準差標準化、z 截至 [-10,10]；最後加權去中心以處理截距。任何 rho 下均使用同一份標準化結果。
- 所有個股量價、法人、技術指標落後至少一個有效股票日期。六個 global 欄位只取老師標記日期嚴格早於 t 的資料；因此美股也比舊 E6 同日期對齊更保守。不得把 E6 差異全部歸因於特徵數或 rho。
- 老師技術指標參數／價格基準未明：保留 RSI，SMA 用變化率、MACD/SMA、ATR/SMA、布林上下軌/中軌與中軌變化；避免直接將還原價格與未知基準 SMA 相除。所有指標仍需既有快照可得性假設。
- 無效價格 10/23 在 lag 前排除；缺昨日資料的初始列不訓練。未使用當日 y 或當日行情作輸入。
- rho 是係數懲罰比例，不是強制預測跟隨昨日的機率，也不保證昨日組係數一定變大。相關特徵的係數不可直接解讀為因果重要性。

## 完整平均 AR 網格（%）

| lambda | A：昨日組 | C rho=.1 | C rho=.25 | C rho=.5 | B rho=1 | C rho=2 | C rho=4 |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.001 | +0.109493 | +0.098297 | +0.086065 | +0.091839 | +0.096709 | +0.102738 | +0.105562 |
| 0.01 | +0.100032 | +0.117526 | +0.128525 | +0.121102 | +0.115444 | +0.120715 | +0.123933 |
| 0.1 | +0.073523 | +0.129953 | +0.129825 | +0.109361 | +0.119986 | +0.138142 | +0.157756 |
| 1 | +0.073502 | +0.198971 | +0.173277 | +0.176317 | +0.148747 | +0.162368 | +0.094546 |

## 每組開發最佳與原候選

以下每組最佳是用這 48 日選出，具有選模偏差；完整網格如上，不只呈現勝者。每日 AR 總和不是複利。

| 策略 | 平均 AR % | 日 AR 總和 % | 準確率 % | 正 AR 日期 |
|---|---:|---:|---:|---:|
| A_lambda0.001_rho1 | +0.109493 | +5.255681 | 51.3750 | 26/48 |
| B_lambda1_rho1 | +0.148747 | +7.139852 | 51.7500 | 25/48 |
| C_lambda1_rho0.1 | +0.198971 | +9.550620 | 52.8750 | 28/48 |
| R14_mixed | +0.269964 | +12.958252 | 54.0000 | 27/48 |
| BCE28_return_cap99 | +0.265417 | +12.740015 | 53.7917 | 31/48 |
| H14_uniform_control | +0.264906 | +12.715473 | 55.3333 | 25/48 |
| Transition_sector | +0.214060 | +10.274863 | 53.6250 | 27/48 |
| Yesterday | -0.156265 | -7.500701 | 48.8750 | 16/48 |

## 分月平均 AR %

| 策略 | 9 月 | 10 月 | 11 月截至 12 日 |
|---|---:|---:|---:|
| A_lambda0.001_rho1 | +0.186729 | +0.155223 | -0.158681 |
| B_lambda1_rho1 | +0.096783 | +0.291279 | -0.036680 |
| C_lambda1_rho0.1 | +0.125560 | +0.322753 | +0.100791 |
| R14_mixed | +0.143256 | +0.298401 | +0.491502 |
| BCE28_return_cap99 | +0.149269 | +0.387694 | +0.265384 |
| H14_uniform_control | +0.161309 | +0.136037 | +0.767178 |
| Transition_sector | +0.237203 | +0.169810 | +0.256046 |
| Yesterday | -0.148449 | -0.110198 | -0.270885 |

## 配對比較與不確定性

按日期配對、5 日循環區塊 bootstrap 3,000 次。每個 C 對相同 lambda 的 B；每個 B 對相同 lambda 的 A。未校正 28 組搜尋，均屬探索性區間。完整值見 paired_bootstrap_exploratory.csv。

| 策略 | 比較對象 | 平均差額 pp | 95% 區間 pp |
|---|---|---:|---|
| A_lambda0.001_rho1 | Yesterday | +0.265758 | [+0.007095, +0.497503] |
| C_lambda1_rho0.1 | B_lambda1_rho1 | +0.050224 | [-0.060847, +0.170876] |
| B_lambda1_rho1 | A_lambda1_rho1 | +0.075245 | [-0.084266, +0.224396] |

## 特徵清單

昨日組：prev_intraday, prev_direction, prev_flat, prev_abs_return, prev_normalized_return, prev_overnight, prev_close_position, prev_upper_wick, prev_lower_wick, prev_range, prev_intraday_lag2, prev_intraday_lag3, prev_streak, prev_intraday_ma3, prev_intraday_ma5, prev_market_return, prev_market_up, prev_peer_return, prev_peer_up, prev_relative_return。

其他組：foreign_net_to_volume, trust_net_to_volume, foreign_hold_delta, foreign_hold_level, prev_volume_ratio20, prev_cc_vol20, prev_cc_momentum3, prev_cc_momentum5, prev_peer_foreign, prev_volume_change, prev_amount_ratio20, prev_amount_change, prev_trades_ratio20, prev_trades_change, prev_amount_per_trade_ratio20, prev_foreign_ratio_ma3, prev_foreign_ratio_ma5, prev_trust_ratio_ma3, prev_trust_ratio_ma5, prev_dealer_a_ratio, prev_dealer_a_ratio_ma3, prev_dealer_a_ratio_ma5, prev_dealer_b_ratio, prev_dealer_b_ratio_ma3, prev_dealer_b_ratio_ma5, prev_hold_change5, prev_rsi, prev_rsi_change, prev_sma_change, prev_macd_relative, prev_atr_relative, prev_bb_upper_relative, prev_bb_lower_relative, prev_bb_mid_change, prev_cc_momentum10, prev_cc_momentum20, g_nasdaq_change, g_sp500_change, g_vix_change, g_vix_level, g_taiex_change, g_kospi_change, g_txoi_change。

## 驗證與重現

通過三個日期（9/1、10/27、11/12）的前綴不變性，以及修改所有當日個股非鍵欄位與當日全球數值不影響當日特徵。全部 28 設定的第一日閉式解，均與獨立 sklearn 欄縮放 Ridge 解一致。另檢查 train 日期、逐日增加 50 列、預測唯一性、跨策略實際值一致、AR 和準確率重算。
歷史發布時間與修訂資料仍未完成稽核，保守日期落後不等於完整盤前可用性保證。此期間已看過，沒有新獨立測試；未生成未來提交。

```sh
.venv/bin/python experiments/e7_1_grouped_ridge.py
.venv/bin/python scripts/report_e7_1.py
```

來源與程式 SHA-256 見 config.json。需要原始 ZIP 與 E7.0 私有預測檔作控制組；原始及逐日／逐股資料僅保存在 gitignored data/live/E7.1。

![rho comparison](../results/E7.1/rho_comparison.svg)
