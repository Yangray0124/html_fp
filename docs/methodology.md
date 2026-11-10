# Experiment methodology

This is an educational historical backtest, not the official Phase 1/2 competition score.

## Target
For each designated stock, predict `y=1` if adjusted close exceeds adjusted open, else `y=0`. An intraday return is `r=(close-open)/open`, and AR averages `(2*yhat-1)*r` over stock/day pairs.

## Time split
| Set | Dates | Samples |
|---|---|---:|
| Train | 2020–2024 | 60,784 |
| Validation | 2025 Jan–Jun | 5,800 |
| Test | 2025 Jul–Dec | 6,340 |

All 50 stocks share a single model, but each row is a stock on a trading date. The split is chronological, not random.

## Features
11 lagged predictors: `prev_intraday_return`, `prev_close_return`, `prev_volume_ratio` (volume/20-day average), `prev_rsi`, `prev_atr_ratio` (ATR/close), `prev_sma_gap` (close/SMA-1), `prev_macd_ratio` (MACD/close), `prev_foreign_volume_ratio` (foreign net buying/volume), `prev_nasdaq_return`, `prev_sp500_return`, `prev_vix`.

Each predictor comes from a preceding stock trading day; the global index data are joined by date then shifted one stock row. **This is only conservative illustrative backtesting**, not a verified market-timestamp alignment for live 09:00 Asia/Taipei submissions.

## Leakage and model selection
- Never feed same-day `y` or `realized_return` into inputs.
- Fit median imputer and scaler only on Train.
- E1.0 uses sklearn LogisticRegression(max_iter=1000), no validation hyperparameter search.
- E1.1 uses mini-batch GD, batch=512, learning-rate=0.05, L2=0.001, seed=42, patience=12. Select epoch by lowest Validation CE, then restore its weights (best epoch=13, stopped at 25).
- Do not tune using the Test results repeatedly; use new walk-forward splits.
- Some phase-1 labels already exist in class data. They cannot count as out-of-sample evidence if used during training.

## Limitations
Both LR baselines predict down almost all the time; neither beats Always Down on 2025 Test AR. Results omit fees, slippage, transaction feasibility and financial risk. Strong correlation between stocks on one day reduces effective independent sample size. Next: feature ablation, AR-aware model selection and walk-forward evaluation.
