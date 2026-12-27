"""Drag surrogates on the AhmedML dataset (500 Ahmed body variants, Ashton et al. 2024, CC BY-SA 4.0).

    bash cases/get_ahmedml.sh            # downloads the small tables to data/ahmedml
    python3 cases/ahmedml_surrogate.py   # writes results/ahmedml_*.csv and fig_ml_gp_surrogate.png

Six geometry inputs, drag coefficient at the dataset's fixed reference area as output.
Five models are compared with 5-fold cross-validation; the Gaussian process is then
trained on all 500 shapes and evaluated for the standard Ahmed body from 6 to 70 deg.
"""
import os

import lightgbm as lgb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import ConstantKernel as Ck, Matern, WhiteKernel
from sklearn.linear_model import RidgeCV
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import KFold, cross_val_predict
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data", "ahmedml")
RES = os.path.join(HERE, "..", "results")
FEAT = ["body-length", "body-height", "body-width", "front-arc-diameter",
        "slant-angle-degrees", "slant-surface-length"]


def load():
    rows = []
    for i in range(1, 501):
        g = pd.read_csv(f"{DATA}/geo_parameters_{i}.csv")
        f = pd.read_csv(f"{DATA}/force_mom_{i}.csv", skipinitialspace=True)
        r = g.iloc[0].to_dict()
        r.update(cd=float(f["cd"].iloc[0]), cl=float(f["cl"].iloc[0]), run=i)
        rows.append(r)
    return pd.DataFrame(rows)


def gp_model():
    k = Ck(1.0) * Matern(length_scale=np.ones(len(FEAT)), nu=2.5) + WhiteKernel(1e-4)
    return make_pipeline(StandardScaler(), GaussianProcessRegressor(
        k, normalize_y=True, n_restarts_optimizer=2, random_state=0))


def main():
    df = load()
    df.to_csv(f"{RES}/ahmedml_table.csv", index=False)
    X, y = df[FEAT].values, df["cd"].values
    models = {
        "Ridge (quadratic)": make_pipeline(StandardScaler(), PolynomialFeatures(2),
                                           RidgeCV(alphas=np.logspace(-4, 2, 20))),
        "Gaussian process": gp_model(),
        "Random forest": RandomForestRegressor(500, min_samples_leaf=2, random_state=0, n_jobs=-1),
        "LightGBM": lgb.LGBMRegressor(n_estimators=800, learning_rate=0.02, num_leaves=15,
                                      min_child_samples=10, subsample=0.8, subsample_freq=1,
                                      colsample_bytree=0.9, verbose=-1, random_state=0),
        "Neural network (MLP)": make_pipeline(StandardScaler(), MLPRegressor(
            hidden_layer_sizes=(64, 64), alpha=1e-3, max_iter=5000, early_stopping=True,
            random_state=0)),
    }
    kf = KFold(5, shuffle=True, random_state=0)
    cvp = {}
    for name, m in models.items():
        p = cross_val_predict(m, X, y, cv=kf)
        cvp[name] = p
        print(f"{name:22s} R2={r2_score(y, p):.3f} MAE={mean_absolute_error(y, p):.4f}")
    pd.DataFrame(cvp | {"cd": y}).to_csv(f"{RES}/ahmedml_cv_predictions.csv", index=False)

    gp = gp_model().fit(X, y)
    ang = np.linspace(6, 70, 200)
    Xa = np.array([[1044, 288, 389, 200, a, 222] for a in ang])
    mu, sd = gp.predict(Xa, return_std=True)
    pd.DataFrame({"angle": ang, "cd_gp": mu, "sd": sd}).to_csv(
        f"{RES}/ahmedml_gp_angle_sweep.csv", index=False)
    print("GP length scales:", gp[-1].kernel_)

    fig, ax = plt.subplots(1, 2, figsize=(7.2, 3.6), gridspec_kw={"width_ratios": [1, 1.25]})
    fig.subplots_adjust(wspace=0.55, bottom=0.32, top=0.9, left=0.08, right=0.98)
    a = ax[0]
    p = cvp["Gaussian process"]
    sc = a.scatter(y, p, c=df["slant-angle-degrees"], cmap="viridis", s=9, lw=0)
    lo, hi = 0.17, 0.56
    a.plot([lo, hi], [lo, hi], color="0.4", lw=0.8, ls="--")
    a.set_xlim(lo, hi); a.set_ylim(lo, hi); a.set_aspect("equal")
    a.set_xlabel("$C_d$ from CFD (AhmedML)"); a.set_ylabel("$C_d$ predicted (held out)")
    a.set_title(f"Gaussian process, R² = {r2_score(y, p):.2f}", loc="left")
    fig.colorbar(sc, ax=a, fraction=0.046, pad=0.03).set_label("Slant angle (°)")
    b = ax[1]
    b.scatter(df["slant-angle-degrees"], y, s=7, color="0.65", lw=0, label="AhmedML shapes (n = 500)")
    b.fill_between(ang, mu - 1.96 * sd, mu + 1.96 * sd, color="#2b6cb0", alpha=0.2, lw=0)
    b.plot(ang, mu, color="#2b6cb0", lw=1.6, label="GP, standard body (95% band)")
    b.plot([25, 35], [0.285, 0.257], "s", ms=6, mfc="white", mec="k", mew=1.3, label="Experiment (Ahmed 1984)")
    b.plot([25, 35], [0.291, 0.250], "D", ms=5, color="#c05621", label="Own CFD (RANS 25°, IDDES 35°)")
    b.axvspan(28, 36, color="#e53e3e", alpha=0.08, lw=0)
    b.text(32, 0.175, "critical range", ha="center", va="bottom", fontsize=7, color="#9b2c2c")
    b.set_xlabel("Slant angle (°)"); b.set_ylabel("$C_d$"); b.set_xlim(5, 71); b.set_ylim(0.17, 0.56)
    b.set_title("Drag across slant angles", loc="left")
    fig.legend(*b.get_legend_handles_labels(), loc="lower center", ncol=2, fontsize=7,
               frameon=False, bbox_to_anchor=(0.5, 0.0))
    fig.savefig(f"{RES}/fig_ml_gp_surrogate.png", dpi=400)


if __name__ == "__main__":
    main()
