# E6.0 — November 12 fixed-strategy extension

## E6.0 fixed-strategy extension through 2026-11-12

Audited `1112.zip`: adds November 12; zero changed historical CSV cells against `1111.zip` across all 101 files. Kept the original 16 strategies, parameters, 90-day inverse-square time weighting and thresholds unchanged. Fitted 16 models on 83,224 valid stock-days through November 11; evaluated 50 stocks on November 12, then appended to the preserved 47-date results (now 48 dates / 2,400 stock-days). No model selection or parameter changes on this new date. All prior development dates remain opened; November 12 is now also opened. This is retrospective evaluation after receiving outcomes, not a recorded pre-09:00 forecast. Global release-time / revision availability caveats remain unresolved.

Actual November 12: 14 UP, 36 DOWN, zero FLAT; mean intraday return -2.434458%. BCE28 predicted 36 UP: TP=14, FP=22, TN=14, FN=0. It caught every rising stock but incorrectly bought 22 falling stocks. Its AR +0.112282% ranks last among the 16 trained strategies, below AlwaysDown +2.434458%. This identifies the prediction error, not its causal feature attribution.

Cumulative Ridge mixed now leads (+0.269964% mean AR), followed by BCE28 (+0.265417%) and uniform Huber (+0.264906%). BCE28 still has most positive-AR dates (31/48); uniform Huber has highest model accuracy (55.3333%). Differences are small; no claim of statistical superiority from this added date. Huber polynomial leads today but still has negative cumulative AR: do not choose by one day. Single-date bootstrap intervals are uninformative and omitted.

| Strategy | 11/12 AR % | 11/12 accuracy % | 48-day mean AR % | Sum daily AR % | Accuracy % | Positive AR dates |
|---|---:|---:|---:|---:|---:|---:|
| R14_mixed | +0.574414 | 54.0 | +0.269964 | +12.958252 | 54.0000 | 27/48 |
| BCE28_return_cap99 | +0.112282 | 56.0 | +0.265417 | +12.740015 | 53.7917 | 31/48 |
| H14_uniform_control | +2.588797 | 78.0 | +0.264906 | +12.715473 | 55.3333 | 25/48 |
| LR14_raw | +2.434458 | 72.0 | +0.168817 | +8.103213 | 53.4583 | 23/48 |
| H14_signed_square | +2.434458 | 72.0 | +0.099591 | +4.780386 | 52.4167 | 24/48 |
| H14_raw | +2.434458 | 72.0 | +0.088441 | +4.245185 | 51.8750 | 23/48 |
| R14_trig | +2.005340 | 68.0 | +0.078721 | +3.778585 | 51.8750 | 24/48 |
| H14_mixed | +2.690763 | 82.0 | +0.066029 | +3.169372 | 50.3750 | 26/48 |
| H12_no_US | +2.490787 | 78.0 | +0.053647 | +2.575048 | 51.5417 | 25/48 |
| LR14_poly2 | +1.270910 | 60.0 | +0.048510 | +2.328488 | 50.9167 | 20/48 |
| R14_raw | +2.434458 | 72.0 | +0.042256 | +2.028306 | 50.7917 | 26/48 |
| H14_abs | +2.434458 | 72.0 | +0.039298 | +1.886302 | 50.6250 | 23/48 |
| R14_poly2 | +1.900870 | 64.0 | +0.033549 | +1.610347 | 50.3333 | 25/48 |
| AlwaysDown | +2.434458 | 72.0 | +0.012103 | +0.580949 | 52.2083 | 21/48 |
| H28_context | +2.277454 | 74.0 | +0.009059 | +0.434816 | 51.1250 | 25/48 |
| H14_poly2 | +2.704410 | 80.0 | -0.003264 | -0.156692 | 51.0417 | 26/48 |
| AlwaysUp | -2.434458 | 28.0 | -0.012103 | -0.580949 | 47.7917 | 27/48 |
| H14_trig | +2.434458 | 72.0 | -0.066270 | -3.180944 | 49.8750 | 22/48 |
| Yesterday | -1.479479 | 44.0 | -0.156265 | -7.500701 | 48.8750 | 16/48 |

Daily AR sum is not compound return. Aggregate results and source hashes: `results/E6.0/2026-11-12/`; private stock-level predictions: `data/live/E6.0_2026-11-12/`. Training cutoff, row uniqueness, all 50 stocks per group, finite outputs, prefix invariance and same-day outcome perturbation checks passed.

Reproduce the new day with:
```sh
.venv/bin/python experiments/e6_0_daily_online.py --update-zip data/1112.zip --start 2026-11-12 --end 2026-11-12 --outdir results/E6.0/2026-11-12 --private-dir data/live/E6.0_2026-11-12 --workers 4
```
