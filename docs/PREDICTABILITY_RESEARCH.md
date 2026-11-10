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

**Tree Model is explicitly postponed at the user's request.** First explore simple-rule controls and improve date-based walk-forward, The 2026/06–08 Test has now been opened; do not tune future rules on that period.

## E0.2: Year-ago same-date direction vs yesterday, with opened 2026 Test

**Status update (2026-11-10): The reserved 2026-06-01 through 2026-08-31 evaluation period has now been opened once by explicit user request.** Fixed deterministic rules E0.1 and E0.2 were selected before inspecting that Test's actual outcomes, but the period must **not be reused as pristine validation for any future model**.

- Data: fixed `Top50@Y` 50 stocks × **64** trading days = **3,200** stock-day outcomes, all available in the course ZIP. September 2026 is unavailable in the ZIP.
- **E0.1 yesterday:** the previous available stock trading session's binary y. Test directional Accuracy **52.375%**; contest Signed AR **+0.141109%**; buy-if-yesterday-UP, else cash mean **+0.097951%** per stock-day; simulated portfolio equity **1.063185** from initial 1 across 64 days.
- **E0.2 year ago:** look up the same calendar date one year earlier, or the nearest PREVIOUS stock trading day if holiday/weekend. Test directional Accuracy **48.719%**, contest Signed AR **−0.028199%**; buy-if-year-ago-UP, else cash mean **+0.013297%** per stock-day; simulated portfolio equity **1.007416**.
- **Always Down**: Test Signed AR **−0.054793%**; directional Accuracy **52.656%**. **Always Up**: Signed AR **+0.054793%**, Accuracy **47.344%**.
- **Development 2021–2025 (60,674 eligible stock-days; 1,214 dates):** E0.1 Signed AR **−0.009930%**, E0.2 Signed AR **+0.024775%**, Always Down **+0.026870%**. The rule rankings reverse in 2026. This is not stable evidence for an annual periodicity or a guaranteed short-term momentum effect.
- Monthly 2026 Test Signed AR: June E0.1 **+0.0942%**, E0.2 **−0.2903%**; July E0.1 **+0.2979%**, E0.2 **+0.3335%**; August E0.1 **+0.0237%**, E0.2 **−0.1450%**. Concentration / market shifts matter.
- Use caution interpreting 3,200 rows: only **64 distinct dates** and many correlated stock returns. Post-hoc simple daily-block bootstrap for E0.1 incremental AR over Always Down has a wide 95% interval that includes zero; no claim of significant positive predictive edge should be made.

Source [E0.2 code](../experiments/e0_2_follow_last_year.py), [period metrics](../results/E0.2/period_metrics.csv), [test plot](../results/E0.2/test_equity_monthly_2026_06_08.svg) and [dataset status](../docs/PROJECT_CONTEXT.md). Compound equity curves are illustrations (equal-weight daily rebalance, no costs, financing, taxes, or short-sale constraints) **not** competition mean AR. The buy/cash alternative is not a valid abstention option in the binary contest.

**Tree Model E2.0 is deferred** at the user's request. Prioritize intuitive baseline rules and properly defined walk-forward comparisons.

## E2.0 Random Forest — new model family completed

User explicitly requested Random Forest as the next experiment, so the earlier "Tree Model deferred" plan is **superseded**. E2.0 uses 80 trees in each of three fixed configurations, the same 11 lagged predictors, and 7 chronological expanding-window folds (2023 H1 through 2026 Jan-May). Hyperparameters selected by **mean validation cross entropy** (not Validation AR or opened 2026 Jun–Aug results). Selected: **RF-small** max_depth 4, min_samples_leaf 200, max_features sqrt, random seed 42; mean fold CE 0.687360; only 3/7 validation periods beat Always Down's AR.

Train on all history through 2026-05-31 (77,674 stock-days), then merely **report** the already-opened 2026/06–08 historical Test (64 days × 50 = 3,200 outcomes). On that period: Random Forest CE 0.695717, Accuracy 52.59%, AR **−0.053546%**, predicts UP only **8 of 3,200 (0.25%)**. Logistic Regression newly refit on the same data: AR −0.058943%; Always Down −0.054793%; fixed simple E0.1 yesterday-direction AR +0.141109%. Historical scores, no transactional costs or 09:00 feature availability verification.

RF differed from Always Down on only **4 of the 64 trading days**. Observed AR improvement vs Always Down is **+0.001247 percentage points**; basic **day-block bootstrap** (10,000 draws, seed 42) on daily mean differences gives approximate 95% interval **[−0.0091, +0.0118] percentage points**, containing 0. This is exploratory uncertainty, not a guarantee or a full statistical test (serial market autocorrelation remains). There is no evidence yet of robust improvement. The test was revealed earlier for E0.1/E0.2 and is therefore NOT a pristine holdout, even if E2.0 hyperparameters were chosen exclusively from past folds.

Top RF impurity-based split importances: previous Nasdaq return 23.1%, S&P 500 return 19.2%, previous VIX 15.3%. Importance indicates split-criterion contribution, **not causal effects**, reliable future predictability, or 09:00 availability. Model's mean predicted-up probability on opened test is ≈44.51%, below the 50% hard threshold on almost all observations; this is a major reason for predicted-down collapse. Any future class-weight or decision-threshold adjustment must be selected on past chronological folds, NOT the opened 2026 historical Test.

[Run script](../experiments/e2_0_random_forest.py) · [all fold results](../results/E2.0/walk_forward_folds.csv) · [RF hyperparameter summary](../results/E2.0/candidate_summary.csv) · [opened-test metrics](../results/E2.0/split_metrics.csv) · [walk-forward figure](../results/E2.0/walk_forward_metrics.svg).

## What past ML experiments showed

E1.0 / E1.1 (linear logistic), E1.2 (degree-2 features), E1.3 (linear / sin/cos / combined) have **not consistently beaten Always Down** on already-inspected periods. In E1.3, apparent Validation advantage was highly concentrated on **2025-04-11**: all 50 selected stocks predicted UP, mean intraday return +5.11%; that one day explained ~94.9% of combined linear+sin/cos's improvement over Always Down on 2025 H1 Validation. Do **not** delete that day; use multiple market regimes, per-day aggregation, and robustness diagnostics.

## Next evaluation design — agreed direction, not executed yet

1. Internal Walk-Forward folds: Train using only history, validate future contiguous blocks, repeat across years (e.g. 2023H1, 2023H2, 2024H1, 2024H2, 2025H1, 2025H2, 2026 Jan–May where appropriate). Given we already inspected 2025 H2 / 2026 Jan-May in old experiments, these periods are now development evidence, not pristine future test.
2. Pick **model family, preprocessing, thresholds, regularization and AR/CE selection metric** based only on past walk-forward folds. Preserve **date blocks** in resampling.
3. Refit the chosen model on all legitimately usable history through **2026-05-31**, noting that **the 2026-06-01～2026-08-31 Test was already opened for E0.1/E0.2**, so it is not a pristine test for future model choices. The ZIP provides labels for 6～8, but seeing a label does not mean it was available on the prediction morning. Only last-known information may enter features.
4. The full Phase 1 target is **2026-06-01～09-30 (84 specified days)**. The current ZIP stops August 31, so September needs appropriate data or official submission scoring.
5. For Phase 2, generate predictions **before 09:00 Taipei**. Check whether every feature (especially US and TW market fields) had actually been published by cutoff. A model trained with last-known price/RSI cannot use the target day's full open/high/low/close.
6. Report Accuracy, CE, AR, predicted-UP fraction, conditional realized return on predicted UP, per-day mean and variance, stability across walk-forward windows, and performance vs Always Down. Look for persistence across independent dates and regimes, not just average score.

## Interpret results conservatively

A low Validation Cross Entropy indicates better probability forecasts in THAT validation period, not necessarily profitable trades. A gain concentrated in one market day is fragile. If a model cannot beat a simple prior on repeated chronologically distinct windows, it has not yet demonstrated a reliable directional signal. Good performance in one window may be chance, market-drift mismatch or leakage; don't automatically assume it captures an exploitable law.
