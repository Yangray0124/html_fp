# Predictability: What our first experiments actually show

Updated: 2026-11-10. This is a research note, NOT proof that financial markets are predictable or unpredictable.

## What we are predicting

Binary label `y=1` if today's **adjusted close > adjusted open**, else 0. We predict **intraday** direction for the class's designated 50 Taiwan stocks. Financial market movements can have statistical dependencies but are affected by noise, shocks, selection effects, and nonstationary regimes. Classification accuracy alone does not measure value; the contest ranks simulated `AR = mean((2*yhat-1)*realized_intraday_return)`, excluding transaction costs.

## A simple empirical sanity check (using only dates through 2025-12-31)

Using all 50 designated stocks from the provided ZIP in 2020–2025:

- 72,924 stock-date rows available. For the preceding-day sign test, the first day per stock has no lagged label, so **72,874** eligible rows remain.
- Of those lag-valid rows, `y=1` rate ≈ **45.05%**.
- Naive rule: `predict today = yesterday's y`. Its accuracy ≈ **50.30%**, and simulated AR ≈ **−0.0220%**.
- Trivial baseline `always predict DOWN (0)`: simulated AR ≈ **+0.0281%** on the exact same lag-valid rows. Its directional accuracy would be approximately **54.95%**.

The naive momentum/sign-persistence hypothesis is not useful here. This DOES NOT rule out combinations involving volatility, order flow, global-market indicators or nonlinear conditional signals.

These 72k rows are NOT 72k independent days: many stocks share the same market shocks. Compare and bootstrap at the **trading-day** level. Stock pool `Top50@Y` may introduce a survivorship/selection bias when used for historical analysis of 2020.

## E0.1: explicit yesterday-direction strategy and buy/cash comparison (completed)

The earlier simple predictability sanity check is now archived as reproducible **E0.1**: [code](../experiments/e0_1_follow_yesterday.py), [yearly CSV](../results/E0.1/period_metrics.csv) and [yearly chart](../results/E0.1/yearly_ar_2020_2025.svg).

Uses the fixed Top50@Y universe, 2020–2025 only, 72,874 valid rows and 1,458 distinct trading days. For each stock and date, previous *available stock-trading-day* y determines today's direction at open, then simulated return at close:

- **Direction-following:** `hat_y_t = y_{t-1}` (long if UP, short if DOWN): accuracy 50.30%, stock-day AR **−0.0220%**, compounded illustrative equity 0.7129 from start 1.
- **Long-only buy/cash:** if `y_{t-1}=1`, buy at open and exit at close; else sit in cash: mean return over *all stock-days* **−0.0251%**, compounded illustrative equity 0.6862. This is an investment thought experiment, not a compliant contest signed-AR forecast, because the contest does not allow abstaining/cash.
- **Always Down / Always Up:** mean stock-day return **+0.0281% / −0.0281%**, illustrative equity **1.4423 / 0.6352**. The Always Down portfolio implies shorting 50 stocks on every trading day, which is not automatically feasible or profitable net of trading costs.
- Among stocks with yesterday UP, today's mean open-to-close return was **−0.0557%**; yesterday DOWN, today's mean was **−0.0056%**. These averages directly explain why buying after an UP day loses in this historical period.

Year-by-year signed AR for yesterday-following: 2020 −0.0822%, 2021 −0.0477%, 2022 +0.0087%, 2023 +0.0174%, 2024 −0.0008%, 2025 −0.0268%. Variable signs across years warn against inferring a stable persistence rule. Do not confuse daily compounded simulated portfolio value with the contest's arithmetic average AR. All results use adjusted open/close without fees, taxes, interest, margin, liquidity or executable-price corrections.

**Tree Model is explicitly postponed at the user's request.** First explore simple-rule controls and improve date-based walk-forward, without looking at reserved 2026/06–08 labels.

## What past ML experiments showed

E1.0 / E1.1 (linear logistic), E1.2 (degree-2 features), E1.3 (linear / sin/cos / combined) have **not consistently beaten Always Down** on already-inspected periods. In E1.3, apparent Validation advantage was highly concentrated on **2025-04-11**: all 50 selected stocks predicted UP, mean intraday return +5.11%; that one day explained ~94.9% of combined linear+sin/cos's improvement over Always Down on 2025 H1 Validation. Do **not** delete that day; use multiple market regimes, per-day aggregation, and robustness diagnostics.

## Next evaluation design — agreed direction, not executed yet

1. Internal Walk-Forward folds: Train using only history, validate future contiguous blocks, repeat across years (e.g. 2023H1, 2023H2, 2024H1, 2024H2, 2025H1, 2025H2, 2026 Jan–May where appropriate). Given we already inspected 2025 H2 / 2026 Jan-May in old experiments, these periods are now development evidence, not pristine future test.
2. Pick **model family, preprocessing, thresholds, regularization and AR/CE selection metric** based only on past walk-forward folds. Preserve **date blocks** in resampling.
3. Refit the chosen model on all legitimately usable history through **2026-05-31**, then perform a **single historical holdout assessment on 2026-06-01～2026-08-31** if this window is still reserved. The ZIP provides labels for 6～8, but seeing a label does not mean it was available on the prediction morning. Only last-known information may enter features.
4. The full Phase 1 target is **2026-06-01～09-30 (84 specified days)**. The current ZIP stops August 31, so September needs appropriate data or official submission scoring.
5. For Phase 2, generate predictions **before 09:00 Taipei**. Check whether every feature (especially US and TW market fields) had actually been published by cutoff. A model trained with last-known price/RSI cannot use the target day's full open/high/low/close.
6. Report Accuracy, CE, AR, predicted-UP fraction, conditional realized return on predicted UP, per-day mean and variance, stability across walk-forward windows, and performance vs Always Down. Look for persistence across independent dates and regimes, not just average score.

## Interpret results conservatively

A low Validation Cross Entropy indicates better probability forecasts in THAT validation period, not necessarily profitable trades. A gain concentrated in one market day is fragile. If a model cannot beat a simple prior on repeated chronologically distinct windows, it has not yet demonstrated a reliable directional signal. Good performance in one window may be chance, market-drift mismatch or leakage; don't automatically assume it captures an exploitable law.
