"""Transformers and feature maths shared by training and inference (pickled inside the model)."""
from __future__ import annotations

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

SEC_FEATURES = ["log_revenue", "revenue_growth", "profit_margin", "age_years", "log_funding_sought",
                "runway_months", "has_prior_funding"]
SEC_LABELS = {"log_revenue": "Revenue size", "revenue_growth": "Revenue growth", "profit_margin": "Profit margin",
              "age_years": "Company age", "log_funding_sought": "Amount sought", "runway_months": "Cash runway",
              "has_prior_funding": "Earlier funding"}


def sec_features(*, revenue, prior_revenue, net_income, age_years, funding_sought, cash, annual_costs,
                 has_prior_funding, revenue_growth=None, profit_margin=None) -> dict:
    """One feature row. Money is in US dollars; anything unknown stays NaN (never zero)."""
    def num(v):
        return np.nan if v is None else float(v)

    revenue, prior_revenue, net_income = num(revenue), num(prior_revenue), num(net_income)
    cash, costs, sought = num(cash), num(annual_costs), num(funding_sought)
    if revenue_growth is None:
        revenue_growth = (revenue - prior_revenue) / prior_revenue if prior_revenue > 0 else np.nan
    if profit_margin is None:
        profit_margin = net_income / revenue if revenue > 0 else np.nan
    return {
        "log_revenue": np.log1p(max(revenue, 0.0)) if revenue == revenue else np.nan,
        "revenue_growth": float(revenue_growth),
        "profit_margin": float(profit_margin),
        "age_years": num(age_years),
        "log_funding_sought": np.log1p(sought) if sought > 0 else np.nan,
        "runway_months": min(cash / (costs / 12), 120.0) if cash >= 0 and costs > 0 else np.nan,
        "has_prior_funding": float(bool(has_prior_funding)),
    }


class Winsorizer(TransformerMixin, BaseEstimator):
    """Clip each column to the quantiles seen in the training data; NaN is left for the imputer."""

    def __init__(self, lower: float = 0.01, upper: float = 0.99):
        self.lower = lower
        self.upper = upper

    def fit(self, X, y=None):
        values = np.asarray(X, dtype=float)
        self.low_ = np.nanquantile(values, self.lower, axis=0)
        self.high_ = np.nanquantile(values, self.upper, axis=0)
        self.n_features_in_ = values.shape[1]
        return self

    def transform(self, X):
        return np.clip(np.asarray(X, dtype=float), self.low_, self.high_)
