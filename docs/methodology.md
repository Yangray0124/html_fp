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
