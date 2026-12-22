# LiftLab: Ad Campaign Experimentation and Conversion Analytics

**Did an ad campaign cause more conversions, and was it worth the money?** An A/B test on 588,101 users, followed by an interpretable propensity model and a profit analysis.

## Summary

The ad raised conversion from 1.785% to 2.555%: **+0.769 percentage points (95% CI 0.587 to 0.936), or +43.1% relative (95% CI 30.0% to 57.5%), p ≈ 2 × 10⁻¹³**. The design could detect lifts down to 0.255 pp (80% power). At an assumed ₹1,000 per conversion, the campaign **breaks even at about ₹310 per 1,000 ads, and is profitable below about ₹237 even at the pessimistic end of the lift's 95% CI**. A logistic propensity model ranks users well on held-out data (ROC-AUC 0.850, Brier 0.0228, top-decile lift 5.5x). Lift per user stops rising at around 100 ads, which is a descriptive pattern and the natural cap to test next, not proof that a cap would work.

![Profit per user by ad price](reports/figures/01_breakeven.png)

![Lift and value by exposure](reports/figures/02_value_by_exposure.png)

## Results

### Part 1: A/B test ([notebook 01](notebooks/01_ab_test.ipynb))

| Check | Result |
|---|---|
| Data quality | 588,101 rows, one per user, no nulls |
| Sample ratio | Consistent with 96/4 (p = 0.9998). The designed split isn't published, so this isn't proof |
| Two-proportion z-test | z = 7.37, p ≈ 2 × 10⁻¹³ |
| Bootstrap 95% CI (10,000 resamples) | 0.597 to 0.942 pp |
| Minimum detectable effect | 0.255 pp (14.3% relative) |
| Balanced design, same MDE | 45,167 users per arm, 15.4% of those enrolled |
| Segments significant after Benjamini-Hochberg | 8 of 11 |
| Guardrail: ads per user | Nearly equal: mean 24.82 vs 24.76, P(ad > PSA) = 0.513 |

### Part 2: Propensity model ([notebook 02](notebooks/02_propensity_model.ipynb))

Scores on the untouched 20% test set:

| Model | ROC-AUC | PR-AUC | Brier | Top-decile lift |
|---|---|---|---|---|
| Overall rate (baseline) | 0.500 | 0.025 | 0.0246 | n/a |
| Exposure-bucket lookup (baseline) | 0.816 | 0.102 | 0.0231 | 5.2x |
| **Logistic regression (chosen)** | **0.850** | **0.134** | **0.0228** | **5.5x** |
| Gradient boosting | 0.856 | 0.146 | 0.0227 | 5.6x |

Boosting is slightly better (+0.007 AUC, 95% CI 0.005 to 0.008). I kept logistic regression because its odds ratios can be explained and challenged.

## Decision memo

**The ad works. Run it if ads cost less than about ₹237 per 1,000.** The dataset has no costs, so the decision is stated as a break-even, not a verdict at one guessed price.

**Break-even ad price** (₹ per 1,000 ads; profitable below this)

| Value of a conversion | Low lift (95% CI) | Estimated lift | High lift (95% CI) |
|---|---|---|---|
| ₹500 | 118 | 155 | 189 |
| **₹1,000** | **237** | **310** | **377** |
| ₹2,000 | 473 | 620 | 754 |
| ₹5,000 | 1,183 | 1,549 | 1,885 |

**Break-even conversion value** (₹; profitable above this)

| Ad price per 1,000 | Low lift (95% CI) | Estimated lift | High lift (95% CI) |
|---|---|---|---|
| ₹60 | 254 | 194 | 159 |
| ₹250 | 1,057 | 807 | 663 |
| ₹2,000 (stress case) | 8,453 | 6,454 | 5,304 |

₹60 and ₹250 are the ends of [one agency's 2026 estimate for Facebook ads in India](https://upgrowth.in/?p=27575). ₹2,000 is deliberately extreme.

- **Impact:** 769 extra conversions per 100K users (95% CI 587 to 936).
- **Profit per user at ₹1,000 per conversion:** +₹6.20 at ₹60 per 1,000 ads, +₹1.49 at ₹250 (−₹0.33 in the pessimistic case), and about −₹42 at ₹2,000.
- **Frequency cap (descriptive, not causal):** lift per user peaks in the 76-100 ads band. A cap of 100 would remove 13% of ads and affect 4% of users. Heavy viewers convert more even in the PSA group, so this needs a randomised test.
- **Risks:** real costs unknown, a single campaign and period, and possible ad fatigue.
- **Next test:** randomise the frequency cap (none, 50, 100, 200) with equal arms.

## Reproduce

Python 3.11.

```bash
pip install -r requirements.txt
# Download the CSV into data/raw/ (link in data/README.md), then run in order:
jupyter nbconvert --to notebook --execute --inplace notebooks/01_ab_test.ipynb
jupyter nbconvert --to notebook --execute --inplace notebooks/02_propensity_model.ipynb
```

Notebook 02 reads the lift that notebook 01 saves, so the order matters. Together they take a couple of minutes. All seeds are fixed at 42.

## Structure

```
data/README.md         where to get the data
sql/                   DuckDB queries: quality checks, CTEs, window functions
src/stats_utils.py     reusable test, interval, power and calibration functions
notebooks/             01 A/B test, 02 propensity model
reports/figures/       charts
reports/*.json         the numbers quoted above, written by the notebooks
```

## Limitations

- **Post-treatment features (Part 2).** `total ads`, day and hour are measured during the campaign. The model describes who converts. It can't be used to pick targets before a campaign starts.
- **Post-treatment segments (Part 1).** Lift by exposure is descriptive. Heavy browsers see more ads and buy more, so it doesn't prove that more ads cause more conversions.
- **Single test period.** Nothing here shows whether the effect lasts, fades or varies by season.
- **Undocumented design.** The designed split isn't published. The SRM check only confirms the data is consistent with 96/4, a ratio read from that same data.
- **No cost data.** The conversion value is an assumption and the ad prices are outside estimates. The measured lift doesn't depend on either.
- **Descriptive frequency pattern.** Users weren't assigned a number of ads, so the 100-ad pattern isn't causal evidence for a cap.
