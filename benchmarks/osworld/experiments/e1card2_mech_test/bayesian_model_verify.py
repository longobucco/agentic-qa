#!/usr/bin/env python3
"""Pre-registered Hierarchical Binomial-Logistic Bayesian Model and Verification Simulation.

Primary analysis: w1 = 0.0 (Phase 1 primary os data only, n=20 independent).
Sensitivity analyses: w1 = 0.5 and w1 = 1.0 (combining exploratory X10 with Phase 1).

Exact deterministic numerical quadrature (zero MCMC variance).
"""

from __future__ import annotations

import json
import math
import pathlib
import random


def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def log_binom_logistic_cond(b: int, c: int, theta: float) -> float:
    """Exact conditional paired logistic log-likelihood: b | (b+c, theta) ~ Bin(b+c, sigmoid(theta))."""
    m = b + c
    if m == 0:
        return 0.0
    p = sigmoid(theta)
    p = min(max(p, 1e-12), 1.0 - 1e-12)
    return b * math.log(p) + c * math.log(1.0 - p)


def log_x10_effective_lik(theta: float, deff: float = 4.4648) -> float:
    """Task-clustered effective Binomial-Logistic log-likelihood for X10 (A0: 14/50, e1card2: 22/50).

    Profiles over baseline log-odds alpha1 at the MLE for each theta, scaled by 1/deff
    where deff = 1 + (5 - 1) * 0.8662 = 4.4648 from empirical baseline ICC.
    """
    n_eff = 50.0 / deff
    y0 = 14.0 / deff
    y1 = 22.0 / deff
    # Profile over alpha1 on a fine grid (deterministic, fast)
    best = -1e18
    for i in range(-40, 41):
        a = i * 0.1
        p0 = min(max(sigmoid(a), 1e-12), 1.0 - 1e-12)
        p1 = min(max(sigmoid(a + theta), 1e-12), 1.0 - 1e-12)
        ll = y0 * math.log(p0) + (n_eff - y0) * math.log(1.0 - p0) + y1 * math.log(p1) + (n_eff - y1) * math.log(1.0 - p1)
        if ll > best:
            best = ll
    return best


def fit_binomial_logistic(
    b2: int,
    c2: int,
    w1: float = 0.0,
    mu_sd: float = 0.50,
    tau_sd: float = 0.40,
) -> dict:
    """Exact quadrature posterior for mu_theta under skeptical prior N(0, mu_sd^2), tau ~ HalfNormal(tau_sd)."""
    mu_grid = [-2.5 + 5.0 * i / 100.0 for i in range(101)]
    theta_grid = [-3.0 + 6.0 * i / 60.0 for i in range(61)]
    tau_grid = [0.02 + 0.04 * i for i in range(25)]  # 0.02 .. 0.98

    # Precompute study log-likelihoods on theta_grid
    ll2 = [log_binom_logistic_cond(b2, c2, th) for th in theta_grid]
    ll1 = [w1 * log_x10_effective_lik(th) for th in theta_grid] if w1 > 0.0 else [0.0] * len(theta_grid)

    log_post_mu = []
    for mu in mu_grid:
        lp_mu = -0.5 * (mu / mu_sd) ** 2
        if w1 == 0.0:
            # Single-study model: theta_2 = mu directly under skeptical prior N(0, mu_sd^2)
            val = lp_mu + log_binom_logistic_cond(b2, c2, mu)
            log_post_mu.append(val)
        else:
            # Marginalize over tau and (theta_1, theta_2)
            terms = []
            for tau in tau_grid:
                lp_tau = -0.5 * (tau / tau_sd) ** 2
                # Integrate theta_1 and theta_2 independently given (mu, tau)
                t1_terms = [ll1[j] - 0.5 * ((theta_grid[j] - mu) / tau) ** 2 - math.log(tau) for j in range(len(theta_grid))]
                t2_terms = [ll2[j] - 0.5 * ((theta_grid[j] - mu) / tau) ** 2 - math.log(tau) for j in range(len(theta_grid))]
                m1 = max(t1_terms)
                m2 = max(t2_terms)
                l1 = m1 + math.log(sum(math.exp(x - m1) for x in t1_terms))
                l2 = m2 + math.log(sum(math.exp(x - m2) for x in t2_terms))
                terms.append(lp_tau + l1 + l2)
            mt = max(terms)
            log_post_mu.append(lp_mu + mt + math.log(sum(math.exp(x - mt) for x in terms)))

    m_max = max(log_post_mu)
    weights = [math.exp(x - m_max) for x in log_post_mu]
    z = sum(weights)
    probs = [w / z for w in weights]

    mean_mu = sum(p * m for p, m in zip(probs, mu_grid))
    cdf = 0.0
    q025 = q50 = q975 = mu_grid[0]
    for p, m in zip(probs, mu_grid):
        prev = cdf
        cdf += p
        if prev < 0.025 <= cdf:
            q025 = m
        if prev < 0.50 <= cdf:
            q50 = m
        if prev < 0.975 <= cdf:
            q975 = m

    # Map mu_theta to probability-scale shift at p0=0.50: delta = sigmoid(mu) - 0.50
    p_gt_0 = sum(p for p, m in zip(probs, mu_grid) if m > 0.0)
    p_gt_5pp = sum(p for p, m in zip(probs, mu_grid) if (sigmoid(m) - 0.5) > 0.05)
    p_gt_10pp = sum(p for p, m in zip(probs, mu_grid) if (sigmoid(m) - 0.5) > 0.10)

    return {
        "b2": b2,
        "c2": c2,
        "w1": w1,
        "post_mean_log_odds": round(mean_mu, 4),
        "post_cri95_log_odds": [round(q025, 4), round(q975, 4)],
        "post_median_or": round(math.exp(q50), 3),
        "post_cri95_or": [round(math.exp(q025), 3), round(math.exp(q975), 3)],
        "post_mean_delta_at_p50": round(sigmoid(mean_mu) - 0.5, 4),
        "p_mu_gt_0": round(p_gt_0, 4),
        "p_delta_gt_5pp": round(p_gt_5pp, 4),
        "p_delta_gt_10pp": round(p_gt_10pp, 4),
    }


def run_verification_simulation() -> dict:
    scenarios = [
        ("Null (b=1, c=1)", 1, 1),
        ("Weak (b=3, c=1)", 3, 1),
        ("Moderate (b=5, c=1)", 5, 1),
        ("Strong (b=7, c=0)", 7, 0),
    ]
    scenario_results = {}
    for name, b, c in scenarios:
        scenario_results[name] = {
            f"w1_{w1}": fit_binomial_logistic(b, c, w1=w1) for w1 in (0.0, 0.5, 1.0)
        }

    # Exact null calibration check for w1=0.0 across m=6 discordant pairs (p=0.50)
    # Probability that P(mu > 0 | data) > 0.95 under the null
    null_fpr_m6 = 0.0
    for b in range(7):
        prob_b = math.comb(6, b) * (0.5 ** 6)
        res = fit_binomial_logistic(b, 6 - b, w1=0.0)
        if res["p_mu_gt_0"] > 0.95:
            null_fpr_m6 += prob_b

    # Monte Carlo calibration check (500 draws, n=20, null p10=p01=0.10)
    rng = random.Random(20261127)
    fp_95 = 0
    n_sim = 500
    cache = {}
    for _ in range(n_sim):
        b = c = 0
        for _ in range(20):
            u = rng.random()
            if u < 0.10:
                b += 1
            elif u < 0.20:
                c += 1
        if (b, c) not in cache:
            cache[(b, c)] = fit_binomial_logistic(b, c, w1=0.0)["p_mu_gt_0"]
        if cache[(b, c)] > 0.95:
            fp_95 += 1

    out = {
        "model": "Hierarchical Paired Binomial-Logistic (Primary w1=0.0, Sensitivity w1=0.5/1.0)",
        "priors": {"mu_log_odds": "Normal(0, 0.50^2)", "tau_log_odds": "HalfNormal(0, 0.40^2)"},
        "scenarios": scenario_results,
        "null_calibration_w1_0": {
            "exact_fpr_m6_p_gt_095": round(null_fpr_m6, 4),
            "mc_500_n20_p10_p01_010_fpr_p_gt_095": round(fp_95 / n_sim, 4),
        },
    }
    return out


if __name__ == "__main__":
    res = run_verification_simulation()
    out_path = pathlib.Path(__file__).resolve().parent / "bayesian_verification_sim.json"
    out_path.write_text(json.dumps(res, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(res, indent=2))
