# Experiment methodology

This is an educational historical backtest, not the official Phase 1/2 competition score.

## Target
For each designated stock, predict `y=1` if adjusted close exceeds adjusted open, else `y=0`. An intraday return is `r=(close-open)/open`, and AR averages `(2*yhat-1)*r` over stock/day pairs.

## Time split
| Set | Dates | Samples |
|---|---|---:|
| Train | 2020–2024 | 60,784 |
| Validation | 2025 Jan–Jun | 5,800 |
| Test (previously inspected) | 2025 Jul–Dec | 6,340 |
| Later holdout (now also inspected) | 2026 Jan–May | 4,750 |

All 50 stocks share a single model, but each row is a stock on a trading date. The split is chronological, not random.

## Features
11 lagged predictors: `prev_intraday_return`, `prev_close_return`, `prev_volume_ratio` (volume/20-day average), `prev_rsi`, `prev_atr_ratio` (ATR/close), `prev_sma_gap` (close/SMA-1), `prev_macd_ratio` (MACD/close), `prev_foreign_volume_ratio` (foreign net buying/volume), `prev_nasdaq_return`, `prev_sp500_return`, `prev_vix`.

Each predictor comes from a preceding stock trading day; the global index data are joined by date then shifted one stock row. **This is only conservative illustrative backtesting**, not a verified market-timestamp alignment for live 09:00 Asia/Taipei submissions.

## Leakage and model selection
- Never feed same-day `y` or `realized_return` into inputs.
- Fit median imputer and scaler only on Train.
- E1.0 uses sklearn LogisticRegression(max_iter=1000), no validation hyperparameter search.
- E1.1 uses mini-batch GD, batch=512, learning-rate=0.05, L2=0.001, seed=42, patience=12. Select epoch by lowest Validation CE, then restore its weights (best epoch=13, stopped at 25).
- **E1.2:** train-only median imputation + standardization → second-degree polynomial expansion (11 originals, 11 squares, 55 pairwise cross-products = 77 features) → train-only standardization of expanded features → L2 LogisticRegression(lbfgs). Test C={0.001, 0.01, 0.1, 1} on 2025 H1 Validation CE; select **C=0.001**. E1.2 Test 2025 H2 AR +0.0630%; 2026 Jan–May Holdout AR +0.1547%, still below Always Down (+0.1550%). The expansion did NOT improve performance.
- **Both** 2025 H2 and 2026 Jan–May have now been inspected. Neither is pristine for future hyperparameter decisions. Use new chronological walk-forward folds for honest model selection.
- Some phase-1 labels already exist in class data. They cannot count as out-of-sample evidence if used during training.

## Limitations
Both LR baselines predict down almost all the time; neither beats Always Down on 2025 Test AR. Results omit fees, slippage, transaction feasibility and financial risk. Strong correlation between stocks on one day reduces effective independent sample size. Next: feature ablation, AR-aware model selection and walk-forward evaluation.

## RSI and nonlinear feature interpretation

RSI summarizes recent positive price changes relative to negative price changes (commonly with Wilder smoothing). A typical formula is RSI = 100 − 100/(1+RS), RS = smoothed mean gains / smoothed mean losses. Common 70/30 bands do not guarantee reversal. The dataset has an RSI column, but its exact calculation/lookback has not been checked. The model uses the **previous trading day's RSI** only. See [feature explanations](FEATURES_AND_RSI.md).

Second-degree polynomial logistic regression remains linear in **transformed** features, not original price indicators. Although polynomial and trigonometric basis functions can be linearly independent, features obtained from the same raw variables are often statistically dependent. No sin or cos feature was used in E1.2; a periodic encoding needs a reasoned hypothesis and proper validation.

## Scoring and leakage boundaries

The published project uses mean `(2 * prediction - 1) * (close - open) / open`. Phase 1 uses historical 2026 Jun–Sep data and overlaps existing labels in the course ZIP; that score must not be presented as an independent unseen Test when training or tuning used those labels. Phase 2 requires valid 0/1 predictions submitted before 09:00 local time on each trading session, and feature publication timestamps must be verified. This repository does not yet have a live data-ingestion or submission pipeline.

## E1.3 Trigonometric feature ablation (2026-11-10)

Identical 11 lagged predictors, training chronology and target as E1.0–E1.2. Transform raw predictors to `z=(x − train_mean)/train_std` after a **train-only median imputer**, then compare:

| E1.3 variant | Transformed basis | Feature count | C selected by min Validation CE |
|---|---|---:|---:|
| A linear_only | `z` | 11 | 0.1 |
| B sincos_only | `sin(z), cos(z)` | 22 | 1 |
| C linear_plus_sincos | `z, sin(z), cos(z)` | 33 | 1 |

`sin`/`cos` frequency was pre-fixed to 1 radian per training standard deviation. There are **no quadratic or pairwise interaction terms**. Fit the post-transform scaler on training data only, and select regularization C from `[0.001, 0.01, 0.1, 1]` by minimum **2025 H1 Validation CE** within each variant.

2025 H2 historical Test AR: A **+0.0647%**, B **+0.0687%**, C **+0.0603%**. Always Down is **+0.0715%**. 2026 Jan–May historical holdout is **+0.1460%**, **+0.1469%**, **+0.1547%** vs Always Down **+0.1550%**. Neither period was untouched when this experiment was designed, so these numbers should be used only for descriptive comparisons, **not for further hyperparameter tuning**.

**AR decomposition:** Relative to predicting DOWN for every stock, predicting UP flips the sign of actual return on those selected samples. Therefore `AR_model - AR_always_down = 2 * Pr(predicted_UP) * mean(actual_intraday_return | predicted_UP)` (empirical proportions). E1.3-C: predicted-up fraction **3.0517%** and mean actual return **+1.5208%** in Validation, versus **2.2397%** and **−0.2501%** in 2025 H2. This explains the AR reversal without claiming an underlying causal mechanism.

A post-hoc **daily event sensitivity analysis** found that the Validation AR excess of E1.3-C relative to Always Down is **94.9% concentrated on 2025-04-11**. On that day all 50 selected stocks were predicted UP and their mean intraday return was **+5.1099%**. Without that day, Validation AR changes from **+0.1082%** to **+0.0647%**, and Always Down from **+0.0154%** to **+0.0599%**. This is a *diagnostic*, NOT permission to delete the day or a new independent test. This is exactly why individual stocks from the same session must not be treated as independent events for uncertainty estimation.

The broad class distribution also shifts (Train actual UP **45.35%**, 2025 H2 actual UP **42.57%**). Sin/cos basis functions are linearly independent in a functional sense on ordinary intervals but are not statistically independent of their common source. Most input indicators are NOT periodic. The reason to test sin/cos was hypothesis exploration, not established domain validity. A nonlinearity can reduce CE in one window while leaving the decision-level AR unimproved.

**Next planned** experiment E2.0 (not run): histogram/gradient boosted decision trees, chronological walk-forward evaluation, interpretable feature splits, and explicit constraints against leakage.

## E2.0 — Random Forest, model-family comparison (completed 2026-11-10)

After initially deferring Tree Models, the user explicitly asked for Random Forest. This is a *new model family*, not a polynomial variant or a Gradient Boosted Tree. The existing 11 lagged features are shared with E1.x; a train-only median imputer is used per fold, without StandardScaler (trees do not require normalization). Choose among three predeclared 80-tree configurations (max_depth 4/8/12, min_leaf 200/100/40, max_features=sqrt, seed 42) using **mean validation cross entropy** across seven expanding-window folds: 2023 H1/H2, 2024 H1/H2, 2025 H1/H2, 2026 Jan–May. Selected RF-small (depth 4, leaf 200), mean validation CE 0.687360. It beat Always Down AR only 3/7 validation folds.

Refit on the full history available through 2026-05-31 (77,674 stock-days). On **2026/06～08 already-opened historical Test**, RF Accuracy 52.59%, CE 0.695717, mean signed AR −0.053546%, UP rate 0.25% (8 of 3200). Same-data refitted Logistic AR −0.058943%, Always Down −0.054793%, prior E0.1 direction-following +0.141109%. The RF's small 0.001247-percentage-point advantage over Always Down appears on just 4 trading days and is not robust to day-based uncertainty estimates (exploratory bootstrap 95% interval approximately [−0.0091%, +0.0118%] in percentage-point AR uplift).

**Do not tune using this Test**: it was already opened for E0.1/E0.2, and cannot be counted as unseen evidence for a new model. Source feature alignment for global indices may not meet 09:00 Taipei live cutoff. Feature importances are impurity-based, subject to statistical bias, and not causal. Full rerunnable script: [E2.0](../experiments/e2_0_random_forest.py); aggregate evidence: [results/E2.0](../results/E2.0/).

## E0.3 and E2.1: additional fixed-rule and Global-only comparisons

**E0.3:** previous STOCK `y` from exactly three calendar months before the target session, falling back only to the nearest earlier available session if the anniversary was closed. Unlike `shift(60)`, this does NOT mean 60 prior stock trading days. No fitting. The 2026 Jun–Aug already-opened Test has 3,200 stock-days: Accuracy 49.625%, Signed AR −0.0020%, and long-only buy/no-trade average across every stock-day +0.0264% (no trade counts as 0). E0.1 previous-day signed AR on the same rows +0.1411%. Detailed CSV: [E0.3 results](../results/E0.3/period_metrics.csv).

**E2.1:** Global-only equals exactly the **three original E1.x predictors** `prev_nasdaq_return`, `prev_sp500_return`, `prev_vix`, not all six Global CSV columns. Same RF-small config 80 trees/depth4/leaf200 and same logistic C=1 compared on 3 vs 11 features and seven chronological expanding folds. No hyperparameter search on opened 2026 June–August Test. Both Global3 models predicted DOWN on all 3200 opened-test stock-days, Signed AR −0.054793%; Global3 Logistic improved CE to 0.693579 vs full Logistic 0.696809. This illustrates probability quality can improve without an effective directional AR improvement. Details [E2.1 results](../results/E2.1/split_metrics.csv).

**Date alignment:** E1.x global-market `nasdaq_return` / `sp500_return` are computed from the Global CSV close series, then merged with each stock on **nominal date**, then `.shift(1)` along each stock's trading rows. `prev_vix` is an absolute VIX value, not VIX daily return. Data available from Global CSV but **unused** so far: `^TWII`, `^KS11`, `TX_OI`. Joining and shifting one stock date is not exactly matching the last legally available U.S. session at Taipei 09:00; the source timezone/holiday/release-time audit is still pending.

**TAIEX relationship:** Contemporaneous correlations computed from adjusted stock close-to-close and `^TWII` price index close-to-close on joined dates 2020–2025. `Pearson r` is co-movement, `beta = Cov(stock,index)/Var(index)` describes historical linear exposure. Neither measures causal influence, stock's market-cap weight, or forward predictive power; using current-date index close before the open would be leakage. The Top50 list contains 48 listed and 2 OTC companies. [Full table](TOP50_COMPANIES_TAIEX.md).

## Time-zone correction: U.S. indices in the course Global CSV (new, 2026-11-11)

**Corrections supersede earlier assumptions** about `prev_nasdaq_return`, `prev_sp500_return`, `prev_vix`. We observed in the teacher's `data/global/global_data.csv` that for Taiwan date 2020-01-03 the values `^IXIC=9092.19` and `^GSPC=3257.85` match actual **U.S. 2020-01-02** closes, and for Taiwan 2020-01-06 `^IXIC=9020.77`, `^GSPC=3234.85` match **U.S. 2020-01-03** closes. Thus the CSV's US fields appear already labeled with the Taiwan date after US overnight trading. Their values are ordinarily known around 04:00–05:00 Taipei, before the 09:00 Phase 2 cutoff, **subject to source-data publication and all-market/holiday verification**.

The shared loader in `experiments/e1_1_logistic_early_stopping.py` computes `nasdaq_return` and `sp500_return` within Global, joins `date` to Taiwan stock `date`, then takes another per-stock `.shift(1)`. For US columns this could add an unnecessary extra stock trading-day lag. Keep historical E1.x/E2.x runs unchanged and accurately labeled, and use a NEW experiment to evaluate corrected as-of/availability-aligned data. Never "correct" old scores in-place. `^TWII`, `^KS11` and `TX_OI` are regional/same-day close or end-of-day sources and **not available for Taiwan 09:00 same-day prediction**.

Pearson correlations in [the Top50 global study](TOP50_GLOBAL_INDICES.md) use 2020–2025 historical rows aligned on the teacher's Taiwan `date` and split stock close-close, overnight, and intraday returns. Median r with U.S. aligned NASDAQ returns: overnight **+0.414**, close-close **+0.216**, intraday **−0.040**; S&P500: **+0.411**, **+0.203**, **−0.044**. Nasdaq vs S&P500 return r **+0.949**, so these feature inputs are not independent. VIX is analyzed by change `ΔVIX`, while existing E1.x model's `prev_vix` is VIX absolute *level*. Correlations are descriptive and cannot establish a stable predictive model.

