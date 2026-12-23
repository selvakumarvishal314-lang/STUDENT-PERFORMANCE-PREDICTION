"""Train, evaluate, compare, and persist regression & classification models."""

import json
from datetime import datetime, timezone

import joblib
import matplotlib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.linear_model import LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import (
    ConfusionMatrixDisplay,
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.config import (
    ALL_FEATURES,
    BAND_ORDER,
    CATEGORICAL_FEATURES,
    CLASSIFICATION_TARGET,
    DATA_PATH,
    FIGURES_DIR,
    GRADE_MODEL_PATH,
    METRICS_PATH,
    MODELS_DIR,
    NUMERIC_FEATURES,
    REGRESSION_TARGET,
    SCORE_MODEL_PATH,
)
from src.generate_dataset import save_dataset

plt.rcParams.update(
    {
        "figure.facecolor": "#ffffff",
        "axes.facecolor": "#f8fafc",
        "axes.edgecolor": "#cbd5e1",
        "axes.grid": True,
        "grid.color": "#e2e8f0",
        "grid.linestyle": "--",
        "grid.linewidth": 0.7,
        "font.size": 10,
    }
)


def build_preprocessor() -> ColumnTransformer:
    """Create the shared feature preprocessing pipeline."""
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                CATEGORICAL_FEATURES,
            ),
        ]
    )


def get_feature_names(pipeline: Pipeline) -> list[str]:
    """Extract clean human-readable feature names from a fitted pipeline."""
    preprocessor = pipeline.named_steps["preprocessor"]
    names = []
    for name, _, cols in preprocessor.transformers_:
        if name == "num":
            names.extend(cols)
        elif name == "cat":
            ohe = preprocessor.named_transformers_["cat"]
            names.extend(ohe.get_feature_names_out(cols).tolist())
    return names


def compute_feature_importances(pipeline: Pipeline) -> list[dict]:
    """Return sorted feature importance pairs for linear or tree-based models."""
    estimator = pipeline.named_steps["model"]
    names = get_feature_names(pipeline)
    if hasattr(estimator, "feature_importances_"):
        raw = np.asarray(estimator.feature_importances_, dtype=float)
    elif hasattr(estimator, "coef_"):
        coef = np.asarray(estimator.coef_, dtype=float)
        raw = np.abs(coef).mean(axis=0) if coef.ndim > 1 else np.abs(coef)
    else:
        return []

    total = raw.sum() or 1.0
    normalized = raw / total
    pairs = sorted(
        [
            {"feature": name, "importance": round(float(val) * 100, 2)}
            for name, val in zip(names, normalized)
        ],
        key=lambda item: item["importance"],
        reverse=True,
    )
    return pairs[:12]


def save_eda_and_diagnostic_plots(
    df: pd.DataFrame,
    y_test_reg: pd.Series,
    y_pred_reg: np.ndarray,
    y_test_clf: pd.Series,
    y_pred_clf: np.ndarray,
    feature_importances: list[dict],
    best_reg_name: str,
    best_clf_name: str,
) -> list[str]:
    """Generate evaluation and exploratory charts saved under reports/figures."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    generated = []

    # 1. Final score distribution
    fig, ax = plt.subplots(figsize=(7.5, 4.4))
    ax.hist(df[REGRESSION_TARGET], bins=24, color="#2563eb", alpha=0.82, edgecolor="#ffffff")
    mean_val = float(df[REGRESSION_TARGET].mean())
    ax.axvline(mean_val, color="#dc2626", linestyle="--", linewidth=2, label=f"Mean: {mean_val:.1f}")
    ax.set_title("Distribution of Student Final Scores", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Final Score (0–100)")
    ax.set_ylabel("Number of Students")
    ax.legend()
    fig.tight_layout()
    p1 = FIGURES_DIR / "score_distribution.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    generated.append(p1.name)

    # 2. Correlation heatmap of numeric features + final_score
    corr_cols = NUMERIC_FEATURES + [REGRESSION_TARGET]
    corr = df[corr_cols].corr()
    labels = [c.replace("_", "\n") for c in corr_cols]
    fig, ax = plt.subplots(figsize=(8.6, 6.8))
    im = ax.imshow(corr.values, cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xticks(range(len(corr_cols)))
    ax.set_yticks(range(len(corr_cols)))
    ax.set_xticklabels(labels, fontsize=8, rotation=35, ha="right")
    ax.set_yticklabels([c.replace("_", " ").title() for c in corr_cols], fontsize=8)
    for i in range(len(corr_cols)):
        for j in range(len(corr_cols)):
            val = corr.values[i, j]
            text_color = "#ffffff" if abs(val) > 0.55 else "#0f172a"
            ax.text(j, i, f"{val:.2f}", ha="center", va="center", color=text_color, fontsize=7.5)
    cbar = fig.colorbar(im, ax=ax, shrink=0.82)
    cbar.set_label("Pearson Correlation")
    ax.set_title("Academic Factor Correlation Heatmap", fontsize=12, fontweight="bold", pad=12)
    ax.grid(False)
    fig.tight_layout()
    p2 = FIGURES_DIR / "correlation_heatmap.png"
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    generated.append(p2.name)

    # 3. Actual vs Predicted (Regression)
    fig, ax = plt.subplots(figsize=(6.8, 5.2))
    ax.scatter(y_test_reg, y_pred_reg, alpha=0.62, color="#0ea5e9", edgecolors="#0369a1", linewidth=0.4, s=38)
    lims = [min(y_test_reg.min(), y_pred_reg.min()) - 3, max(y_test_reg.max(), y_pred_reg.max()) + 3]
    ax.plot(lims, lims, color="#dc2626", linestyle="--", linewidth=1.8, label="Perfect Prediction")
    ax.set_xlim(lims)
    ax.set_ylim(lims)
    ax.set_title(f"Actual vs. Predicted Scores ({best_reg_name})", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Actual Final Score")
    ax.set_ylabel("Predicted Final Score")
    ax.legend()
    fig.tight_layout()
    p3 = FIGURES_DIR / "actual_vs_predicted.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    generated.append(p3.name)

    # 4. Feature Importance horizontal bar chart
    if feature_importances:
        top = feature_importances[:10][::-1]
        names = [item["feature"].replace("_", " ").title() for item in top]
        vals = [item["importance"] for item in top]
        fig, ax = plt.subplots(figsize=(7.6, 4.8))
        ax.barh(names, vals, color="#4f46e5", alpha=0.88)
        for i, v in enumerate(vals):
            ax.text(v + 0.3, i, f"{v:.1f}%", va="center", fontsize=8.5, color="#1e293b")
        ax.set_title(f"Top Predictive Factors ({best_reg_name})", fontsize=12, fontweight="bold", pad=12)
        ax.set_xlabel("Relative Importance (%)")
        ax.set_xlim(0, max(vals) * 1.18)
        fig.tight_layout()
        p4 = FIGURES_DIR / "feature_importance.png"
        fig.savefig(p4, dpi=150)
        plt.close(fig)
        generated.append(p4.name)

    # 5. Confusion Matrix (Classification)
    labels_present = [b for b in BAND_ORDER if b in set(y_test_clf) or b in set(y_pred_clf)]
    cm = confusion_matrix(y_test_clf, y_pred_clf, labels=labels_present)
    fig, ax = plt.subplots(figsize=(6.4, 5.2))
    disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=labels_present)
    disp.plot(ax=ax, cmap="Blues", colorbar=False, values_format="d")
    ax.set_title(f"Confusion Matrix ({best_clf_name})", fontsize=12, fontweight="bold", pad=12)
    ax.grid(False)
    fig.tight_layout()
    p5 = FIGURES_DIR / "confusion_matrix.png"
    fig.savefig(p5, dpi=150)
    plt.close(fig)
    generated.append(p5.name)

    return generated


def train_and_evaluate(data_path=DATA_PATH) -> dict:
    """Run the full training, comparison, visualization, and model saving workflow."""
    if not data_path.exists():
        print(f"Dataset not found at {data_path}; generating default dataset...")
        save_dataset(output_path=data_path)

    df = pd.read_csv(data_path)
    X = df[ALL_FEATURES]
    y_reg = df[REGRESSION_TARGET]
    y_clf = df[CLASSIFICATION_TARGET]

    # Single stratified split keeps both tasks evaluated on the exact same held-out students
    X_train, X_test, y_train_reg, y_test_reg, y_train_clf, y_test_clf = train_test_split(
        X, y_reg, y_clf, test_size=0.2, random_state=42, stratify=y_clf
    )

    # ----- Regression models -----
    reg_candidates = {
        "Linear Regression": LinearRegression(),
        "Ridge Regression": Ridge(alpha=1.0),
        "Random Forest Regressor": RandomForestRegressor(
            n_estimators=200, max_depth=12, min_samples_leaf=2, random_state=42, n_jobs=-1
        ),
        "Gradient Boosting Regressor": GradientBoostingRegressor(
            n_estimators=180, learning_rate=0.06, max_depth=3, random_state=42
        ),
    }

    reg_results = []
    best_reg_name = ""
    best_reg_r2 = -np.inf
    best_reg_pipeline = None
    best_reg_preds = None

    print("\n=== Regression Model Comparison (Target: final_score) ===")
    for name, estimator in reg_candidates.items():
        pipe = Pipeline([("preprocessor", build_preprocessor()), ("model", estimator)])
        pipe.fit(X_train, y_train_reg)
        preds = pipe.predict(X_test)
        mae = float(mean_absolute_error(y_test_reg, preds))
        rmse = float(np.sqrt(mean_squared_error(y_test_reg, preds)))
        r2 = float(r2_score(y_test_reg, preds))
        cv_r2 = float(cross_val_score(pipe, X_train, y_train_reg, cv=5, scoring="r2").mean())

        reg_results.append(
            {
                "model": name,
                "mae": round(mae, 3),
                "rmse": round(rmse, 3),
                "r2": round(r2, 4),
                "cv_r2": round(cv_r2, 4),
            }
        )
        print(f"  {name:28s} | MAE={mae:.2f} | RMSE={rmse:.2f} | R²={r2:.4f} | CV R²={cv_r2:.4f}")

        if r2 > best_reg_r2:
            best_reg_r2 = r2
            best_reg_name = name
            best_reg_pipeline = pipe
            best_reg_preds = preds

    # ----- Classification models -----
    clf_candidates = {
        "Logistic Regression": LogisticRegression(max_iter=1000, random_state=42),
        "Random Forest Classifier": RandomForestClassifier(
            n_estimators=220, max_depth=12, min_samples_leaf=2, random_state=42, n_jobs=-1
        ),
        "Gradient Boosting Classifier": GradientBoostingClassifier(
            n_estimators=160, learning_rate=0.06, max_depth=3, random_state=42
        ),
    }

    clf_results = []
    best_clf_name = ""
    best_clf_f1 = -np.inf
    best_clf_pipeline = None
    best_clf_preds = None

    print("\n=== Classification Model Comparison (Target: performance_band) ===")
    for name, estimator in clf_candidates.items():
        pipe = Pipeline([("preprocessor", build_preprocessor()), ("model", estimator)])
        pipe.fit(X_train, y_train_clf)
        preds = pipe.predict(X_test)
        acc = float(accuracy_score(y_test_clf, preds))
        f1 = float(f1_score(y_test_clf, preds, average="weighted"))
        cv_acc = float(cross_val_score(pipe, X_train, y_train_clf, cv=5, scoring="accuracy").mean())

        clf_results.append(
            {
                "model": name,
                "accuracy": round(acc, 4),
                "weighted_f1": round(f1, 4),
                "cv_accuracy": round(cv_acc, 4),
            }
        )
        print(f"  {name:28s} | Acc={acc:.4f} | F1={f1:.4f} | CV Acc={cv_acc:.4f}")

        if f1 > best_clf_f1:
            best_clf_f1 = f1
            best_clf_name = name
            best_clf_pipeline = pipe
            best_clf_preds = preds

    # Persist artifacts
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_reg_pipeline, SCORE_MODEL_PATH)
    joblib.dump(best_clf_pipeline, GRADE_MODEL_PATH)

    feature_importances = compute_feature_importances(best_reg_pipeline)
    figures = save_eda_and_diagnostic_plots(
        df=df,
        y_test_reg=y_test_reg,
        y_pred_reg=best_reg_preds,
        y_test_clf=y_test_clf,
        y_pred_clf=best_clf_preds,
        feature_importances=feature_importances,
        best_reg_name=best_reg_name,
        best_clf_name=best_clf_name,
    )

    band_counts = {band: int((df[CLASSIFICATION_TARGET] == band).sum()) for band in BAND_ORDER}
    report_dict = classification_report(y_test_clf, best_clf_preds, output_dict=True, zero_division=0)

    metrics = {
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset": {
            "rows": int(len(df)),
            "train_rows": int(len(X_train)),
            "test_rows": int(len(X_test)),
            "mean_score": round(float(df[REGRESSION_TARGET].mean()), 2),
            "median_score": round(float(df[REGRESSION_TARGET].median()), 2),
            "std_score": round(float(df[REGRESSION_TARGET].std()), 2),
            "min_score": round(float(df[REGRESSION_TARGET].min()), 1),
            "max_score": round(float(df[REGRESSION_TARGET].max()), 1),
            "pass_rate": round(float((df[REGRESSION_TARGET] >= 50).mean() * 100), 1),
            "band_distribution": band_counts,
        },
        "regression": {
            "best_model": best_reg_name,
            "best_r2": round(best_reg_r2, 4),
            "models": sorted(reg_results, key=lambda x: x["r2"], reverse=True),
        },
        "classification": {
            "best_model": best_clf_name,
            "best_f1": round(best_clf_f1, 4),
            "models": sorted(clf_results, key=lambda x: x["weighted_f1"], reverse=True),
            "report": report_dict,
        },
        "feature_importances": feature_importances,
        "figures": figures,
    }

    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"\nBest Regressor  : {best_reg_name} (R² = {best_reg_r2:.4f})")
    print(f"Best Classifier : {best_clf_name} (Weighted F1 = {best_clf_f1:.4f})")
    print(f"Saved models to : {MODELS_DIR}")
    print(f"Saved metrics to: {METRICS_PATH}")
    print(f"Saved charts to : {FIGURES_DIR} ({', '.join(figures)})")
    return metrics


if __name__ == "__main__":
    train_and_evaluate()
