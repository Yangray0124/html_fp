"""NTU ML financial prediction: reproducible mini-batch logistic regression.

Train    : 2020-01-01 through 2024-12-31
Validate : 2025-01-01 through 2025-06-30 (choose the best epoch by cross-entropy)
Test     : 2025-07-01 through 2025-12-31 (evaluate once, after selection)

Run:
    pip install numpy pandas scipy scikit-learn matplotlib
    python logreg_early_stopping.py --zip fin_pred_data.zip

This is an educational backtest, not a Phase 2 live submission.
"""
from __future__ import annotations

import argparse
import io
import json
import zipfile
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.special import expit
from sklearn.impute import SimpleImputer
from sklearn.metrics import log_loss
from sklearn.preprocessing import StandardScaler


FEATURES = [
    'prev_intraday_return', 'prev_close_return', 'prev_volume_ratio',
    'prev_rsi', 'prev_atr_ratio', 'prev_sma_gap', 'prev_macd_ratio',
    'prev_foreign_volume_ratio', 'prev_nasdaq_return', 'prev_sp500_return',
    'prev_vix',
]


def load_features(zip_path: Path) -> pd.DataFrame:
    with zipfile.ZipFile(zip_path) as z:
        stock_ids = json.loads(z.read('data/info.json'))['Top50@Y']
        market = pd.read_csv(io.BytesIO(z.read('data/global/global_data.csv')),
                             parse_dates=['date']).sort_values('date')
        market['nasdaq_return'] = market['^IXIC'].pct_change(fill_method=None)
        market['sp500_return'] = market['^GSPC'].pct_change(fill_method=None)

        blocks = []
        for stock_id in stock_ids:
            d = pd.read_csv(io.BytesIO(z.read(f'data/market/{stock_id}.csv')),
                            parse_dates=['date']).sort_values('date').copy()
            close = d['etl:adj_close']
            open_ = d['etl:adj_open']
            volume = d['price:成交股數']

            # Features from the preceding STOCK trading day only.
            d['prev_intraday_return'] = (close / open_ - 1).shift(1)
            d['prev_close_return'] = close.pct_change(fill_method=None).shift(1)
            d['prev_volume_ratio'] = (volume / volume.rolling(20, min_periods=5).mean()).shift(1)
            d['prev_rsi'] = d['RSI'].shift(1)
            d['prev_atr_ratio'] = (d['ATR'] / close).shift(1)
            d['prev_sma_gap'] = (close / d['SMA'] - 1).shift(1)
            d['prev_macd_ratio'] = (d['MACD'] / close).shift(1)
            d['prev_foreign_volume_ratio'] = (
                d['institutional_investors_trading_summary:外陸資買賣超股數(不含外資自營商)'] /
                volume
            ).shift(1)

            # Conservative date alignment for illustrative backtesting.
            # A real submission must verify source timestamps before 09:00 TW.
            d = d.merge(market[['date', 'nasdaq_return', 'sp500_return', '^VIX']],
                        how='left', on='date')
            d['prev_nasdaq_return'] = d['nasdaq_return'].shift(1)
            d['prev_sp500_return'] = d['sp500_return'].shift(1)
            d['prev_vix'] = d['^VIX'].shift(1)

            # The outcome is NOT used to form the same date's input features.
            d['realized_return'] = close / open_ - 1
            d['stock_id'] = stock_id
            blocks.append(d[['date', 'stock_id', 'y', 'realized_return'] + FEATURES])
        return pd.concat(blocks, ignore_index=True)


def metrics(y: np.ndarray, realized_return: np.ndarray, p_up: np.ndarray) -> dict:
    yhat = (p_up >= 0.5).astype(int)
    return dict(
        cross_entropy=log_loss(y, p_up, labels=[0, 1]),
        accuracy=float((yhat == y).mean()),
        ar=float(np.mean((2 * yhat - 1) * realized_return)),
        predicted_up=float(yhat.mean()),
        always_down_ar=float(-realized_return.mean()),
        always_down_acc=float((y == 0).mean()),
    )


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument('--zip', default='fin_pred_data.zip', type=Path)
    p.add_argument('--outdir', default='results/E1.1', type=Path)
    p.add_argument('--epochs', default=150, type=int)
    p.add_argument('--batch-size', default=512, type=int)
    p.add_argument('--learning-rate', default=0.05, type=float)
    p.add_argument('--l2', default=0.001, type=float)
    p.add_argument('--patience', default=12, type=int)
    p.add_argument('--seed', default=42, type=int)
    args = p.parse_args()
    args.outdir.mkdir(parents=True, exist_ok=True)

    df = load_features(args.zip)
    df[FEATURES] = df[FEATURES].replace([np.inf, -np.inf], np.nan)
    train = df[df.date < '2025-01-01'].copy()
    val = df[(df.date >= '2025-01-01') & (df.date < '2025-07-01')].copy()
    test = df[(df.date >= '2025-07-01') & (df.date < '2026-01-01')].copy()

    # Fit imputation and scaling on TRAIN only: no data leakage from val/test.
    imputer = SimpleImputer(strategy='median')
    scaler = StandardScaler()
    Xtrain = scaler.fit_transform(imputer.fit_transform(train[FEATURES]))
    Xval = scaler.transform(imputer.transform(val[FEATURES]))
    Xtest = scaler.transform(imputer.transform(test[FEATURES]))
    ytrain = train.y.to_numpy(dtype=float)
    yval = val.y.to_numpy(dtype=float)
    ytest = test.y.to_numpy(dtype=float)
    rtrain = train.realized_return.to_numpy()
    rval = val.realized_return.to_numpy()
    rtest = test.realized_return.to_numpy()

    # Logistic regression: p_up = sigmoid(X @ w + b)
    # Mini-batch gradient for y in {0,1}: X.T @ (p - y) / batch_size.
    w = np.zeros(Xtrain.shape[1], dtype=float)
    b = 0.0
    rng = np.random.default_rng(args.seed)
    best_val_loss = float('inf')
    best_epoch = 0
    best_parameters = None
    no_improvement = 0
    history = []

    for epoch in range(1, args.epochs + 1):
        shuffled = rng.permutation(len(ytrain))
        n_batches = int(np.ceil(len(shuffled) / args.batch_size))
        for rows in np.array_split(shuffled, n_batches):
            Xbatch, ybatch = Xtrain[rows], ytrain[rows]
            error = expit(Xbatch @ w + b) - ybatch
            grad_w = (Xbatch.T @ error) / len(rows) + args.l2 * w
            grad_b = error.mean()
            w -= args.learning_rate * grad_w
            b -= args.learning_rate * grad_b

        train_metrics = metrics(ytrain, rtrain, expit(Xtrain @ w + b))
        val_metrics = metrics(yval, rval, expit(Xval @ w + b))
        history.append({
            'epoch': epoch,
            'train_cross_entropy': train_metrics['cross_entropy'],
            'validation_cross_entropy': val_metrics['cross_entropy'],
            'train_accuracy': train_metrics['accuracy'],
            'validation_accuracy': val_metrics['accuracy'],
            'train_ar': train_metrics['ar'],
            'validation_ar': val_metrics['ar'],
        })

        if val_metrics['cross_entropy'] < best_val_loss - 1e-5:
            best_val_loss = val_metrics['cross_entropy']
            best_epoch = epoch
            best_parameters = (w.copy(), float(b))
            no_improvement = 0
        else:
            no_improvement += 1
        if no_improvement >= args.patience:
            break

    # RESTORE the parameters from the best validation epoch!
    w, b = best_parameters
    history_df = pd.DataFrame(history)
    history_df.to_csv(args.outdir / 'epoch_metrics.csv', index=False)
    weights_df = pd.DataFrame({'feature': FEATURES, 'standardized_weight': w})
    weights_df.to_csv(args.outdir / 'best_weights.csv', index=False)

    figure, ax = plt.subplots(figsize=(8.2, 4.8))
    ax.plot(history_df.epoch, history_df.train_cross_entropy, label='Train CE')
    ax.plot(history_df.epoch, history_df.validation_cross_entropy, label='Validation CE')
    ax.axvline(best_epoch, linestyle='--', label=f'Best epoch = {best_epoch}')
    ax.set(xlabel='Epoch (full pass through training rows)', ylabel='Cross entropy',
           title='Mini-batch logistic regression: train vs validation loss')
    ax.legend()
    ax.grid(alpha=0.2)
    figure.tight_layout()
    figure.savefig(args.outdir / 'loss_curve.svg', dpi=160)
    plt.close(figure)

    figure, ax = plt.subplots(figsize=(8.2, 4.3))
    ax.plot(history_df.epoch, 100 * history_df.validation_ar, label='Validation AR')
    ax.axvline(best_epoch, linestyle='--', label=f'Best CE epoch = {best_epoch}')
    ax.set(xlabel='Epoch', ylabel='Validation AR (%)',
           title='Validation AR (selection still uses cross entropy)')
    ax.legend()
    ax.grid(alpha=0.2)
    figure.tight_layout()
    figure.savefig(args.outdir / 'validation_ar_curve.svg', dpi=160)
    plt.close(figure)

    results = []
    for name, dataset, X, y, r in [
        ('train', train, Xtrain, ytrain, rtrain),
        ('validation', val, Xval, yval, rval),
        ('test', test, Xtest, ytest, rtest),
    ]:
        probs = expit(X @ w + b)
        m = metrics(y, r, probs)
        m['split'] = name
        m['rows'] = len(y)
        results.append(m)
        print(f"{name:10s} n={len(y):5d} CE={m['cross_entropy']:.6f} "
              f"Acc={100*m['accuracy']:6.2f}% AR={100*m['ar']:+.4f}% "
              f"Up={100*m['predicted_up']:5.2f}% "
              f"AlwaysDownAR={100*m['always_down_ar']:+.4f}%")
        if name == 'test':
            output = dataset[['date', 'stock_id', 'y', 'realized_return']].copy()
            output['predicted_probability_up'] = probs
            output['prediction'] = (probs >= .5).astype(int)
            output.to_csv(args.outdir / 'test_predictions.csv', index=False)

    pd.DataFrame(results).to_csv(args.outdir / 'split_metrics.csv', index=False)
    (args.outdir / 'config.json').write_text(json.dumps({
        'experiment_id': 'E1.1',
        'best_epoch': best_epoch, 'stopped_after_epoch': len(history),
        'best_validation_cross_entropy': best_val_loss,
        'intercept': b,
        'learning_rate': args.learning_rate, 'batch_size': args.batch_size,
        'l2': args.l2, 'patience': args.patience, 'seed': args.seed,
        'selection_rule': 'min validation cross entropy, with 1e-5 tolerance',
    }, indent=2), encoding='utf-8')
    print(f"\nBest validation CE at epoch {best_epoch}, "
          f"stopped after epoch {len(history)}; intercept b={b:.6f}")
    print('Best standardized weights:')
    for feature, wi in zip(FEATURES, w):
        print(f'  {feature:32s} {wi:+.6f}')
    print(f'\nResults saved in: {args.outdir.resolve()}')


if __name__ == '__main__':
    main()