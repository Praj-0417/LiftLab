"""Reusable statistics helpers for the ad-campaign experiment.

Convention: "treatment" is the ad arm and "control" is the PSA arm. Every
difference is treatment minus control.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import brentq
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.power import NormalIndPower
from statsmodels.stats.proportion import (
    confint_proportions_2indep,
    proportion_effectsize,
    proportions_ztest,
)

SEED = 42


def srm_test(n_treatment: int, n_control: int, intended_treatment_share: float) -> dict:
    """Sample-ratio-mismatch check: chi-square goodness of fit against the intended split.

    A tiny p-value (0.001 is the usual alarm level) means users went missing or were
    misrouted, and no downstream result can be trusted until that is explained.
    """
    total = n_treatment + n_control
    expected = [total * intended_treatment_share, total * (1 - intended_treatment_share)]
    chi2, p = stats.chisquare([n_treatment, n_control], f_exp=expected)
    return {"chi2": float(chi2), "p_value": float(p),
            "expected_treatment": expected[0], "expected_control": expected[1]}


def compare_proportions(x_t: int, n_t: int, x_c: int, n_c: int, alpha: float = 0.05) -> dict:
    """Two-sided, two-proportion z-test with CIs for the absolute and relative difference.

    The absolute CI uses Newcombe's method and the relative CI the log risk ratio. Both
    behave better than the plain Wald interval when rates are close to zero.
    """
    z, p = proportions_ztest([x_t, x_c], [n_t, n_c])
    lo, hi = confint_proportions_2indep(x_t, n_t, x_c, n_c, compare="diff",
                                        method="newcomb", alpha=alpha)
    rlo, rhi = confint_proportions_2indep(x_t, n_t, x_c, n_c, compare="ratio",
                                          method="log", alpha=alpha)
    rate_t, rate_c = x_t / n_t, x_c / n_c
    return {"rate_treatment": rate_t, "rate_control": rate_c, "z": float(z), "p_value": float(p),
            "abs_diff": rate_t - rate_c, "abs_ci_low": float(lo), "abs_ci_high": float(hi),
            "rel_lift": rate_t / rate_c - 1, "rel_ci_low": float(rlo - 1),
            "rel_ci_high": float(rhi - 1)}


def bootstrap_lift(x_t: int, n_t: int, x_c: int, n_c: int, n_boot: int = 10_000,
                   seed: int = SEED) -> pd.DataFrame:
    """Non-parametric bootstrap of the absolute and relative lift.

    Resampling n yes/no outcomes with replacement gives a success count that is exactly
    Binomial(n, observed rate). Drawing the count directly is therefore the same bootstrap
    as resampling rows, without building 10,000 arrays of 588K users.
    """
    rng = np.random.default_rng(seed)
    rate_t = rng.binomial(n_t, x_t / n_t, n_boot) / n_t
    rate_c = rng.binomial(n_c, x_c / n_c, n_boot) / n_c
    return pd.DataFrame({"abs_diff": rate_t - rate_c, "rel_lift": rate_t / rate_c - 1})


def minimum_detectable_effect(baseline: float, n_control: int, n_treatment: int,
                              power: float = 0.80, alpha: float = 0.05) -> dict:
    """Smallest true uplift the design detects with the given power (two-sided test).

    Solves for Cohen's h, then converts it back to a treatment rate.
    """
    h = NormalIndPower().solve_power(nobs1=n_control, ratio=n_treatment / n_control,
                                     power=power, alpha=alpha, alternative="two-sided")
    target = brentq(lambda p: proportion_effectsize(p, baseline) - h, baseline, 0.999)
    return {"cohens_h": float(h), "mde_abs": target - baseline, "mde_rel": target / baseline - 1}


def balanced_n_per_arm(cohens_h: float, power: float = 0.80, alpha: float = 0.05) -> int:
    """Users needed in EACH arm of a 50/50 test to detect the same effect size."""
    return int(np.ceil(NormalIndPower().solve_power(effect_size=cohens_h, ratio=1.0, power=power,
                                                    alpha=alpha, alternative="two-sided")))


def segment_lift(df: pd.DataFrame, segment: str, alpha: float = 0.05) -> pd.DataFrame:
    """Lift with CI and raw p-value inside each level of `segment`."""
    rows = []
    for level, g in df.groupby(segment, observed=True):
        t = g.loc[g.test_group == "ad", "converted"]
        c = g.loc[g.test_group == "psa", "converted"]
        rows.append({"segment_type": segment, "segment": str(level), "n_ad": len(t),
                     "n_psa": len(c), "conv_psa": int(c.sum()),
                     **compare_proportions(int(t.sum()), len(t), int(c.sum()), len(c), alpha)})
    return pd.DataFrame(rows)


def add_bh_correction(table: pd.DataFrame, alpha: float = 0.05) -> pd.DataFrame:
    """Benjamini-Hochberg adjusted p-values across every row of `table`."""
    out = table.copy()
    reject, p_adj, _, _ = multipletests(out["p_value"], alpha=alpha, method="fdr_bh")
    out["p_bh"], out["significant_bh"] = p_adj, reject
    return out


def mann_whitney(a, b) -> dict:
    """Two-sided Mann-Whitney U with the probability-of-superiority effect size.

    P(A > B), counting ties as half, is 0.5 when neither group tends to be larger. With
    huge samples the p-value is almost always tiny, so read this number first.
    """
    u, p = stats.mannwhitneyu(a, b, alternative="two-sided", method="asymptotic")
    return {"u": float(u), "p_value": float(p), "prob_superiority": float(u / (len(a) * len(b)))}


def expected_calibration_error(y, p, n_bins: int = 10) -> float:
    """Mean |observed - predicted| over equal-count bins, weighted by bin size."""
    d = pd.DataFrame({"y": np.asarray(y, float), "p": np.asarray(p, float)})
    d["bin"] = pd.qcut(d["p"].rank(method="first"), n_bins, labels=False)
    g = d.groupby("bin").agg(y=("y", "mean"), p=("p", "mean"), n=("y", "size"))
    return float(((g.y - g.p).abs() * g.n).sum() / g.n.sum())


def population_stability_index(expected: pd.Series, actual: pd.Series, bins) -> float:
    """PSI between two samples of one feature. Rule of thumb: <0.1 stable, >0.25 shifted."""
    e = pd.cut(expected, bins, include_lowest=True).value_counts(normalize=True, sort=False)
    a = pd.cut(actual, bins, include_lowest=True).value_counts(normalize=True, sort=False)
    e, a = e.clip(lower=1e-6), a.clip(lower=1e-6)
    return float(((a - e) * np.log(a / e)).sum())
