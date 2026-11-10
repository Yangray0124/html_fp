# Feature guide — RSI, nonlinear transformations, and availability

## RSI — Relative Strength Index (相對強弱指標)
RSI measures the **relative strength of recent upward versus downward price changes**. It is bounded between 0 and 100. A common Wilder-smoothed RSI uses changes over a 14-period lookback:

`RS = Wilder-average(gains) / Wilder-average(losses)`

`RSI = 100 - 100/(1+RS)`.

Example: average gain 2 and average loss 1 → RS = 2 → RSI ≈ 66.7.

Typical trader reference bands are 70 ("overbought") and 30 ("oversold"), but these are **not deterministic sell/buy rules**: in trending markets RSI can remain above 70 or below 30 for extended periods. The course dataset has a column named `RSI`; the precise lookback and computation convention of that column **have not been independently verified**, so do not assume it is definitely Wilder-14.

Our code uses `prev_rsi = RSI.shift(1)` for each individual stock: when forecasting today's open-to-close direction, only yesterday's completed RSI is allowed.

## Other 11 lagged feature names
- `prev_intraday_return`: previous close/open − 1.
- `prev_close_return`: prior close-to-prior-prior close change.
- `prev_volume_ratio`: previous share volume / historical 20-trading-day average volume.
- `prev_atr_ratio`: previous ATR / previous close (volatility magnitude, not sign).
- `prev_sma_gap`: previous close / SMA − 1 (price relative to moving average).
- `prev_macd_ratio`: previous MACD / previous close (trend/momentum measure).
- `prev_foreign_volume_ratio`: previous foreign net buying shares / traded shares.
- `prev_nasdaq_return`, `prev_sp500_return`, `prev_vix`: lagged global-market features with simplified date alignment (must verify real timestamps for live use).

## Why use degree-2 nonlinear features?
Linear Logistic Regression uses `sigmoid(wᵀx+b)`, which has a **linear decision boundary in x**. Feature expansion `phi(x)=[x1, ..., x11, x1², ..., x11², x1*x2, ..., x10*x11]` makes a nonlinear boundary in the **original x space** (though it remains linear in transformed features).

11 initial features → 11 linear + 11 squares + 55 interactions = 77 expanded features. More flexibility also means greater overfitting risk. E1.2 tested degree 2; **it did not improve AR**.

Sin/cos can be included as features, especially for a genuine cyclical quantity (time of day, time of year, weekday), but adding sin(RSI) without a substantive hypothesis is arbitrary. `sin x` and `cos x` are linearly independent functions on an ordinary interval; their values as random variables derived from the same `X` are **not statistically independent in general**.

## Training and leakage
Always fit imputer/scalers using Train only. Different market time zones mean naive same-date joins can use information not published at Taiwan's 09:00 submission cutoff. Do not interpret any result using current-day close/high/RSI as a legal same-day prediction.

## E1.3 — Comparing linear and trigonometric features

Fixed `z = StandardScaler(SimpleImputer(x))`, with both fitted on Train only. We tested three variants:

- `z` alone: 11 original linear terms.
- `sin(z),cos(z)` alone: 22 terms.
- `z,sin(z),cos(z)`: 33 terms.

The trigonometric arguments are **training-standardized values**, not raw RSI (which ranges approximately 0–100), and the frequency is predeclared as **1 radian per training standard deviation**, not chosen by inspecting Test. No `x²` or `xi*xj` terms were added.

For standardized `z` near zero, `sin(z) ≈ z` and `cos(z) ≈ 1 - z²/2`; thus, these extra features locally resemble existing linear and quadratic shapes. Conversely sin/cos oscillate when `z` gets large, which is not an obviously sensible assumption for RSI, volatility or volumes.

**Observed outcomes:** combined linear+sin/cos improved 2025 H1 Validation CE to **0.684361** and Validation AR to **+0.1082%**, but its 2025 H2 Test AR was **+0.0603%**, lower than linear-only **+0.0647%** and Always Down **+0.0715%**. This is not evidence for a useful periodic market signal. See [E1.3 metrics](../results/E1.3/split_metrics.csv) and [project handoff](PROJECT_CONTEXT.md).

## Planned next: Tree-based models

A decision tree learns conditions like RSI > threshold and then splits further on other features. This creates nonlinearity and conditional feature interactions from the training data, without manually choosing a polynomial degree or sine frequency. Individual trees can overfit severely; the E2.0 plan is **Gradient Boosted Decision Trees**, selected on chronological validation folds rather than on already-inspected Test periods. E2.0 has **not been executed**.
