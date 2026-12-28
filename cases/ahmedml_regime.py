"""Regime-aware drag surrogate for the AhmedML shapes (phase A1, chapter 9 of the report).

The lift coefficient separates two flow states near the critical slant angle. A Gaussian-process
classifier predicts the state from the six geometry inputs, and one Gaussian-process regression per
state predicts the drag. The script compares this model with a single Gaussian process in the same
5-fold cross-validation, sweeps the slant angle of the standard body, and runs a learning curve.

    python3 ahmedml_regime.py        (needs results/ahmedml_table.csv from ahmedml_surrogate.py)
"""
import os
import warnings

import numpy as np
import pandas as pd
import lightgbm as lgb
from sklearn.gaussian_process import GaussianProcessClassifier, GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel as C, Matern, WhiteKernel
from sklearn.metrics import accuracy_score, mean_absolute_error, r2_score
from sklearn.model_selection import KFold
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "..", "results")
X_COLS = ["body-length", "body-height", "body-width", "front-arc-diameter",
          "slant-angle-degrees", "slant-surface-length"]
CL_SPLIT = 0.15                      # gap in the lift histogram between 26 and 38 degrees
STANDARD = dict(length=1044, height=288, width=389, front=200, slant_length=222)


def gp():
    kernel = C(1.0) * Matern(length_scale=np.ones(6), nu=2.5) + WhiteKernel(1e-3)
    return GaussianProcessRegressor(kernel, normalize_y=True, n_restarts_optimizer=2, random_state=0)


def classifier():
    return GaussianProcessClassifier(1.0 * Matern(length_scale=np.ones(6), nu=2.5), random_state=0)


def main():
    d = pd.read_csv(os.path.join(RES, "ahmedml_table.csv"))
    X, y = d[X_COLS].values, d.cd.values
    ang = d["slant-angle-degrees"].values
    state = (d.cl.values > CL_SPLIT).astype(int)
    band = (ang >= 26) & (ang < 38)

    # cross-validation: single GP against the regime-aware model, same folds
    p_plain, p_mix, p_hard, prob = (np.zeros(len(y)) for _ in range(4))
    for tr, te in KFold(5, shuffle=True, random_state=0).split(X):
        sc = StandardScaler().fit(X[tr])
        Xt, Xe = sc.transform(X[tr]), sc.transform(X[te])
        p_plain[te] = gp().fit(Xt, y[tr]).predict(Xe)
        pr = classifier().fit(Xt, state[tr]).predict_proba(Xe)[:, 1]
        hi = gp().fit(Xt[state[tr] == 1], y[tr][state[tr] == 1]).predict(Xe)
        lo = gp().fit(Xt[state[tr] == 0], y[tr][state[tr] == 0]).predict(Xe)
        prob[te] = pr
        p_mix[te] = pr * hi + (1 - pr) * lo
        p_hard[te] = np.where(pr > 0.5, hi, lo)
    rows = []
    for name, p in (("single GP", p_plain), ("regime-aware, weighted", p_mix), ("regime-aware, predicted state", p_hard)):
        rows.append(dict(model=name, r2=r2_score(y, p), mae=mean_absolute_error(y, p),
                         mae_26_38=mean_absolute_error(y[band], p[band]),
                         mae_outside=mean_absolute_error(y[~band], p[~band])))
    out = pd.DataFrame(rows)
    out.to_csv(os.path.join(RES, "ahmedml_regime_cv.csv"), index=False)
    print(out.round(4).to_string(index=False))
    print("state classifier accuracy: all %.3f, 26 to 38 deg %.3f"
          % (accuracy_score(state, prob > 0.5), accuracy_score(state[band], prob[band] > 0.5)))

    # standard body swept over the slant angle
    sc = StandardScaler().fit(X)
    Xs = sc.transform(X)
    g_all = gp().fit(Xs, y)
    clf = classifier().fit(Xs, state)
    g_hi = gp().fit(Xs[state == 1], y[state == 1])
    g_lo = gp().fit(Xs[state == 0], y[state == 0])
    angles = np.linspace(10, 50, 161)
    s = STANDARD
    Xq = sc.transform(np.array([[s["length"], s["height"], s["width"], s["front"], a, s["slant_length"]]
                                for a in angles]))
    m_all, s_all = g_all.predict(Xq, return_std=True)
    m_hi, s_hi = g_hi.predict(Xq, return_std=True)
    m_lo, s_lo = g_lo.predict(Xq, return_std=True)
    sweep = pd.DataFrame(dict(angle=angles, gp=m_all, gp_sd=s_all, high=m_hi, high_sd=s_hi,
                              low=m_lo, low_sd=s_lo, p_high=clf.predict_proba(Xq)[:, 1]))
    sweep.to_csv(os.path.join(RES, "ahmedml_regime_sweep.csv"), index=False)
    for a in (25, 35):
        r = sweep.iloc[np.argmin(abs(angles - a))]
        print(f"{a} deg: P(high-lift) {r.p_high:.2f}, high {r.high:.3f}, low {r.low:.3f}, single GP {r.gp:.3f}")

    # learning curve of the single GP and LightGBM
    rng = np.random.default_rng(0)
    lc = []
    for rep in range(3):
        for tr, te in KFold(5, shuffle=True, random_state=rep).split(X):
            for n in (50, 100, 200, 300, 400):
                sub = rng.choice(tr, size=min(n, len(tr)), replace=False)
                sc = StandardScaler().fit(X[sub])
                A, B = sc.transform(X[sub]), sc.transform(X[te])
                e_gp = mean_absolute_error(y[te], gp().fit(A, y[sub]).predict(B))
                lgbm = lgb.LGBMRegressor(n_estimators=800, learning_rate=0.02, num_leaves=15,
                                         min_child_samples=5, verbose=-1).fit(A, y[sub])
                lc.append(dict(rep=rep, n=n, gp=e_gp, lgbm=mean_absolute_error(y[te], lgbm.predict(B))))
    lc = pd.DataFrame(lc)
    lc.to_csv(os.path.join(RES, "ahmedml_learning_curve.csv"), index=False)
    print(lc.groupby("n")[["gp", "lgbm"]].mean().round(4).to_string())


if __name__ == "__main__":
    main()
