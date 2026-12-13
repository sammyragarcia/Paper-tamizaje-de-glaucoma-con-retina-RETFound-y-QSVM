"""Low-label experiments on frozen embeddings: LR, tuned SVM-RBF and simulated QSVM.

Input: an index table (one row per image, same order as every embedding matrix) and
{model_name: embeddings}. Output: seed-level metric rows following the schema checked
by plot_model_comparisons.validate_metrics. Every number comes from this code.
"""

import hashlib
import json

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from quantum_kernel import feature_states

FRACTIONS = (0.01, 0.10, 1.00)
QSVM_FRACTIONS = (0.01, 0.10)
SEEDS = (0, 1, 2, 3, 4)
PCA_DIMS = (4, 6, 8)
SPECIFICITY_TARGET = 0.95
APP_SENSITIVITY_TARGET = 0.90
NEAR_DUPLICATE_THRESHOLD = 0.95
LR_C = (1e-3, 1e-2, 1e-1, 1.0, 10.0)
SVM_C = (0.1, 1.0, 10.0, 100.0)
RBF_GAMMA_FACTORS = (0.1, 0.3, 1.0, 3.0)  # gamma = factor / q
QSVM_BANDWIDTHS = (0.1, 0.2, 0.5, 1.0)  # same grid size as RBF gamma
EXTERNAL_TEST = "PAPILA"
INTERNAL_TEST = "AIROGS-light-v2 test"


def subset_hash(paths):
    return hashlib.sha256("\n".join(sorted(paths)).encode("utf-8")).hexdigest()


def sample_subset(labels, fraction, seed, min_per_class=2):
    """Stratified subset indices into `labels` (positions)."""
    if fraction >= 1.0:
        return np.arange(len(labels))
    rng = np.random.default_rng(seed)
    chosen = []
    for value in np.unique(labels):
        members = np.flatnonzero(labels == value)
        n = max(min_per_class, int(round(fraction * len(members))))
        chosen.append(rng.choice(members, size=n, replace=False))
    return np.sort(np.concatenate(chosen))


def threshold_at_specificity(scores, labels, specificity):
    return float(np.quantile(scores[labels == 0], specificity))


def threshold_at_sensitivity(scores, labels, sensitivity):
    return float(np.quantile(scores[labels == 1], 1.0 - sensitivity))


def bootstrap_auc(labels, scores, n_boot, seed=0):
    rng = np.random.default_rng(seed)
    values = []
    n = len(labels)
    for _ in range(n_boot):
        idx = rng.integers(0, n, n)
        if labels[idx].min() == labels[idx].max():
            continue
        values.append(roc_auc_score(labels[idx], scores[idx]))
    if not values:
        return np.nan, np.nan
    return float(np.percentile(values, 2.5)), float(np.percentile(values, 97.5))


def find_near_duplicates(index, embeddings, threshold=NEAR_DUPLICATE_THRESHOLD):
    """Max centered cosine similarity of each test image against the training set."""
    train = (index["role"] == "train").to_numpy()
    mean = embeddings[train].mean(axis=0)
    unit = embeddings - mean
    unit /= np.linalg.norm(unit, axis=1, keepdims=True) + 1e-12
    train_unit = unit[train]
    train_paths = index.loc[train, "path"].to_numpy()
    rows = []
    for position in np.flatnonzero(index["role"].isin(["internal_test", "external_test"])):
        similarities = train_unit @ unit[position]
        best = int(np.argmax(similarities))
        rows.append(
            {
                "test_dataset": index.iloc[position]["test_name"],
                "path": index.iloc[position]["path"],
                "max_cosine": float(similarities[best]),
                "nearest_train_path": train_paths[best],
                "excluded": bool(similarities[best] >= threshold),
            }
        )
    return pd.DataFrame(rows)


def _fit_lr(x_train, y_train, x_val, y_val):
    scaler = StandardScaler().fit(x_train)
    best = None
    for c in LR_C:
        model = LogisticRegression(C=c, max_iter=5000).fit(scaler.transform(x_train), y_train)
        auc = roc_auc_score(y_val, model.decision_function(scaler.transform(x_val)))
        if best is None or auc > best[0]:
            best = (auc, c, model)
    _, c, model = best
    return (lambda x: model.decision_function(scaler.transform(x))), {"C": c}, scaler, model


def _pca_features(x_train, others, q):
    scaler = StandardScaler().fit(x_train)
    pca = PCA(n_components=q, svd_solver="full").fit(scaler.transform(x_train))
    return [pca.transform(scaler.transform(x)) for x in [x_train, *others]]


def _fit_rbf(z_train, y_train, z_val, y_val, q):
    scaler = StandardScaler().fit(z_train)
    zt, zv = scaler.transform(z_train), scaler.transform(z_val)
    best = None
    for c in SVM_C:
        for factor in RBF_GAMMA_FACTORS:
            model = SVC(C=c, kernel="rbf", gamma=factor / q).fit(zt, y_train)
            auc = roc_auc_score(y_val, model.decision_function(zv))
            if best is None or auc > best[0]:
                best = (auc, {"C": c, "gamma": factor / q}, model)
    _, params, model = best
    return (lambda z: model.decision_function(scaler.transform(z))), params


def _fit_qsvm(z_train, y_train, z_val, y_val):
    low, high = z_train.min(axis=0), z_train.max(axis=0)

    def to_angles(z):
        return np.clip((z - low) / (high - low + 1e-12), 0.0, 1.0) * np.pi

    best = None
    for bandwidth in QSVM_BANDWIDTHS:
        s_train = feature_states(to_angles(z_train), bandwidth)
        s_val = feature_states(to_angles(z_val), bandwidth)
        k_train = np.abs(s_train.conj() @ s_train.T) ** 2
        k_val = np.abs(s_val.conj() @ s_train.T) ** 2
        for c in SVM_C:
            model = SVC(C=c, kernel="precomputed").fit(k_train, y_train)
            auc = roc_auc_score(y_val, model.decision_function(k_val))
            if best is None or auc > best[0]:
                best = (auc, bandwidth, c, model, s_train)
    _, bandwidth, c, model, s_train = best

    def score(z):
        states = feature_states(to_angles(z), bandwidth)
        return model.decision_function(np.abs(states.conj() @ s_train.T) ** 2)

    return score, {"C": c, "bandwidth": bandwidth}


def run_experiments(index, embeddings, n_boot=1000, log=print):
    """Return (external_rows, internal_rows) as DataFrames."""
    roles = index["role"].to_numpy()
    labels = index["label"].to_numpy().astype(int)
    paths = index["path"].to_numpy()
    train_pos = np.flatnonzero(roles == "train")
    val_pos = np.flatnonzero(roles == "val")
    tests = {
        name: np.flatnonzero((index["test_name"] == name).to_numpy() & ~index["excluded"].to_numpy())
        for name in (EXTERNAL_TEST, INTERNAL_TEST)
        if (index["test_name"] == name).any()
    }
    rows, cache = [], {}
    y_val = labels[val_pos]
    for fraction in FRACTIONS:
        for seed in SEEDS:
            chosen = train_pos[sample_subset(labels[train_pos], fraction, seed)]
            digest = subset_hash(paths[chosen])
            y_train = labels[chosen]
            for model_name, emb in embeddings.items():
                x_train, x_val = emb[chosen], emb[val_pos]
                x_tests = {name: emb[pos] for name, pos in tests.items()}
                configs = [("LogisticRegression", 0)]
                configs += [("SVM_RBF", q) for q in PCA_DIMS]
                if fraction in QSVM_FRACTIONS:
                    configs += [("QSVM", q) for q in PCA_DIMS]
                for classifier, q in configs:
                    key = (digest, model_name, classifier, q)
                    if key not in cache:
                        cache[key] = _evaluate(
                            classifier, q, x_train, y_train, x_val, y_val, x_tests,
                            {name: labels[pos] for name, pos in tests.items()}, n_boot,
                        )
                    for test_name, metrics in cache[key].items():
                        rows.append(
                            {
                                "task": "glaucoma",
                                "test_dataset": test_name,
                                "embedding_model": model_name,
                                "classifier": classifier,
                                "label_fraction": fraction,
                                "seed": seed,
                                "train_subset_hash": digest,
                                "pca_components": q,
                                "n_train": len(chosen),
                                **metrics,
                            }
                        )
            log(f"fraction={fraction} seed={seed} done ({len(rows)} rows)")
    frame = pd.DataFrame(rows)
    external = frame[frame["test_dataset"] == EXTERNAL_TEST].reset_index(drop=True)
    internal = frame[frame["test_dataset"] == INTERNAL_TEST].reset_index(drop=True)
    return external, internal


def _evaluate(classifier, q, x_train, y_train, x_val, y_val, x_tests, y_tests, n_boot):
    if classifier == "LogisticRegression":
        score, params, _, _ = _fit_lr(x_train, y_train, x_val, y_val)
        transform = lambda x: x  # noqa: E731
    else:
        names = list(x_tests)
        z_train, z_val, *z_tests = _pca_features(x_train, [x_val, *x_tests.values()], q)
        z_by_name = dict(zip(names, z_tests))
        fit = _fit_rbf if classifier == "SVM_RBF" else _fit_qsvm
        args = (z_train, y_train, z_val, y_val, q) if classifier == "SVM_RBF" else (
            z_train, y_train, z_val, y_val)
        score, params = fit(*args)
        x_val, x_tests = z_val, z_by_name
        transform = lambda x: x  # noqa: E731
    val_scores = score(transform(x_val))
    threshold = threshold_at_specificity(val_scores, y_val, SPECIFICITY_TARGET)
    out = {}
    for name, x_test in x_tests.items():
        y_test = y_tests[name]
        s = score(transform(x_test))
        low, high = bootstrap_auc(y_test, s, n_boot)
        out[name] = {
            "test_auc": float(roc_auc_score(y_test, s)),
            "auc_ci_low": low,
            "auc_ci_high": high,
            "sensitivity_at_fixed_specificity": float((s[y_test == 1] > threshold).mean()),
            "test_specificity_realized": float((s[y_test == 0] <= threshold).mean()),
            "specificity_target": SPECIFICITY_TARGET,
            "selected_threshold": threshold,
            "threshold_source": "validation",
            "val_auc": float(roc_auc_score(y_val, val_scores)),
            "n_test": int(len(y_test)),
            "n_test_positive": int(y_test.sum()),
            "hyperparameters": json.dumps(params),
        }
    return out


def fit_app_model(index, embeddings_retfound):
    """LR on RETFound with 100% labels; probability thresholds for the traffic light."""
    roles = index["role"].to_numpy()
    labels = index["label"].to_numpy().astype(int)
    train, val = roles == "train", roles == "val"
    _, params, scaler, model = _fit_lr(
        embeddings_retfound[train], labels[train], embeddings_retfound[val], labels[val]
    )
    probs = model.predict_proba(scaler.transform(embeddings_retfound[val]))[:, 1]
    derivar = threshold_at_specificity(probs, labels[val], SPECIFICITY_TARGET)
    revisar = min(threshold_at_sensitivity(probs, labels[val], APP_SENSITIVITY_TARGET), derivar)
    thresholds = {
        "derivar_min_prob": derivar,
        "revisar_min_prob": revisar,
        "rule": "Derivar si p > derivar_min_prob (95% especificidad en validacion); "
        "Revisar si p > revisar_min_prob (90% sensibilidad en validacion); si no, Bajo.",
        "status": "PROVISIONAL: pendiente de validacion clinica",
        "hyperparameters": params,
        "validation_auc": float(roc_auc_score(labels[val], probs)),
    }
    return {"scaler": scaler, "model": model}, thresholds
