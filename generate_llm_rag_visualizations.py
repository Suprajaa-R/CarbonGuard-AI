"""Plot measured classifier results from a training/evaluation JSON artifact.

This script never synthesizes curves or metrics. It requires an explicit JSON file
with measured provenance, training history, and held-out predictions.

Expected JSON keys:
  provenance: {status: "measured", synthetic: false, model_name, run_id,
              dataset_sha256, split: "heldout_test"}
  training_history: [{step, train_loss, validation_loss}, ...]
  classification_evaluation: {label_names: [...], y_true: [...], y_prob: [[...], ...]}

Run after training/evaluation has produced the artifact:
  python generate_llm_rag_visualizations.py --metrics path/to/metrics.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


DEFAULT_METRICS = Path(__file__).parent / "backend" / "ml" / "results" / "evaluation_metrics.json"
DEFAULT_OUTPUT = Path(__file__).parent / "visualizations" / "classifier"


def _load_measured_metrics(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise ValueError(
            f"No measured training/evaluation JSON found at {path}. "
            "Train and evaluate the model first; this script does not create example data."
        )
    payload = json.loads(path.read_text(encoding="utf-8"))
    provenance = payload.get("provenance", {})
    required_provenance = ("model_name", "run_id", "dataset_sha256", "split")
    missing = [key for key in required_provenance if not provenance.get(key)]
    if missing:
        raise ValueError(f"Metrics JSON is missing provenance fields: {', '.join(missing)}")
    if provenance.get("status") != "measured" or provenance.get("synthetic") is not False:
        raise ValueError("Refusing to plot results not explicitly marked as measured, non-synthetic data.")
    if provenance.get("split") != "heldout_test":
        raise ValueError("AUROC must be computed from held-out test predictions; split must be 'heldout_test'.")
    return payload


def _validate(payload: dict[str, Any]) -> tuple[list[dict], dict[str, Any]]:
    history = payload.get("training_history")
    evaluation = payload.get("classification_evaluation")
    if not isinstance(history, list) or not history:
        raise ValueError("Metrics JSON must contain non-empty training_history from the actual run.")
    if not isinstance(evaluation, dict):
        raise ValueError("Metrics JSON must contain held-out classification_evaluation.")
    labels = evaluation.get("label_names")
    y_true = evaluation.get("y_true")
    y_prob = evaluation.get("y_prob")
    if not isinstance(labels, list) or len(labels) < 2:
        raise ValueError("classification_evaluation.label_names must list at least two classes.")
    if not isinstance(y_true, list) or not y_true or not isinstance(y_prob, list) or len(y_prob) != len(y_true):
        raise ValueError("Held-out y_true and y_prob must be non-empty and have equal row counts.")
    if any(not isinstance(row, list) or len(row) != len(labels) for row in y_prob):
        raise ValueError("Each y_prob row must contain one probability per label name.")
    for row in history:
        for key in ("step", "train_loss", "validation_loss"):
            if key not in row:
                raise ValueError(f"Training history rows must include '{key}'.")
    return history, evaluation


def _plot(payload: dict[str, Any], history: list[dict], evaluation: dict[str, Any], output_dir: Path):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
        from sklearn.metrics import auc, roc_curve
    except ImportError as exc:
        raise RuntimeError(
            "Plotting requires matplotlib, numpy, and scikit-learn. "
            "Install the optional model dependencies from requirements-ml.txt."
        ) from exc

    output_dir.mkdir(parents=True, exist_ok=True)
    provenance = payload["provenance"]
    run_label = f"{provenance['model_name']} · run {provenance['run_id']} · held-out test"

    steps = [row["step"] for row in history]
    train_loss = [row["train_loss"] for row in history]
    val_loss = [row["validation_loss"] for row in history]
    if any(not np.isfinite(v) or v < 0 for v in train_loss + val_loss):
        raise ValueError("Loss values must be finite and non-negative.")

    fig, ax = plt.subplots(figsize=(9, 5), constrained_layout=True)
    ax.plot(steps, train_loss, marker="o", label="Training loss")
    ax.plot(steps, val_loss, marker="o", label="Validation loss")
    ax.set(title=f"Measured classifier training history\n{run_label}", xlabel="Training step", ylabel="Loss")
    ax.grid(alpha=0.25)
    ax.legend()
    fig.savefig(output_dir / "classifier_training_loss.png", dpi=180)
    plt.close(fig)

    labels = evaluation["label_names"]
    y_true = np.asarray(evaluation["y_true"], dtype=int)
    y_prob = np.asarray(evaluation["y_prob"], dtype=float)
    if y_prob.shape != (len(y_true), len(labels)):
        raise ValueError("Held-out probability matrix shape does not match labels and classes.")
    if not np.isfinite(y_prob).all() or (y_prob < 0).any() or (y_prob > 1).any():
        raise ValueError("Held-out class probabilities must be finite values between 0 and 1.")
    if not np.allclose(y_prob.sum(axis=1), 1.0, atol=1e-3):
        raise ValueError("Each held-out probability row must sum to approximately 1.")

    fig, ax = plt.subplots(figsize=(8, 7), constrained_layout=True)
    aucs = {}
    for class_id, name in enumerate(labels):
        binary_truth = (y_true == class_id).astype(int)
        if binary_truth.min() == binary_truth.max():
            continue
        fpr, tpr, _ = roc_curve(binary_truth, y_prob[:, class_id])
        class_auc = auc(fpr, tpr)
        aucs[name] = float(class_auc)
        ax.plot(fpr, tpr, label=f"{name} (AUC {class_auc:.3f})")
    if not aucs:
        raise ValueError("Held-out labels contain no class with both positive and negative examples.")
    ax.plot([0, 1], [0, 1], linestyle="--", color="gray", label="Chance")
    ax.set(xlim=(0, 1), ylim=(0, 1.02), title=f"Measured one-vs-rest ROC-AUC\n{run_label}",
           xlabel="False-positive rate", ylabel="True-positive rate")
    ax.grid(alpha=0.25)
    ax.legend(loc="lower right", fontsize="small")
    fig.savefig(output_dir / "classifier_roc_auc.png", dpi=180)
    plt.close(fig)

    measured_summary = {
        "provenance": provenance,
        "heldout_examples": int(len(y_true)),
        "per_class_auroc": aucs,
        "macro_auroc": float(np.mean(list(aucs.values()))),
        "source_metrics_json": str(payload.get("source_metrics_json", "")),
    }
    (output_dir / "measured_metrics_summary.json").write_text(
        json.dumps(measured_summary, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Plotted measured model results from {provenance['run_id']} into {output_dir}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metrics", type=Path, default=DEFAULT_METRICS,
                        help="Measured training and held-out evaluation JSON")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    payload = _load_measured_metrics(args.metrics)
    history, evaluation = _validate(payload)
    _plot(payload, history, evaluation, args.output_dir)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, json.JSONDecodeError) as exc:
        raise SystemExit(f"[BLOCKED] {exc}") from exc
