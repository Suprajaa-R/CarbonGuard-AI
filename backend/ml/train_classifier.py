"""Train and evaluate CarbonGuard's project-level evidence classifier.

Training is blocked until human-adjudicated project records and optional ML
dependencies are available. Splits are grouped by project to prevent documents
from one project leaking across train, validation, and held-out test partitions.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import sys
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

try:
    import numpy as np
    import torch
    from sklearn.metrics import (
        accuracy_score,
        classification_report,
        confusion_matrix,
        f1_score,
        roc_auc_score,
    )
    from sklearn.model_selection import StratifiedGroupKFold
    from torch.utils.data import DataLoader, Dataset
    from transformers import (
        DistilBertForSequenceClassification,
        DistilBertTokenizerFast,
        get_linear_schedule_with_warmup,
    )
    from torch.optim import AdamW
except ImportError as exc:
    raise SystemExit(
        f"[DEPENDENCY BLOCKED] {exc}. Install optional model dependencies with "
        "pip install -r requirements-ml.txt"
    ) from exc

from backend.ml.prepare_training_data import DATA_FILE, LABEL_NAMES, load_and_validate


BASE_DIR = Path(__file__).parent
MODEL_DIR = BASE_DIR / "carbonguard_classifier"
RESULTS_DIR = BASE_DIR / "results"
METRICS_FILE = RESULTS_DIR / "evaluation_metrics.json"
NUM_LABELS = len(LABEL_NAMES)
MAX_LEN = 384
BATCH_SIZE = 8
EPOCHS = 5
LEARNING_RATE = 2e-5
SEED = 42
EARLY_STOPPING_PATIENCE = 2
LABEL_TO_ID = {label: index for index, label in enumerate(LABEL_NAMES)}


class CarbonDataset(Dataset):
    def __init__(self, records, tokenizer, max_len=MAX_LEN):
        self.records = records
        self.tokenizer = tokenizer
        self.max_len = max_len

    def __len__(self):
        return len(self.records)

    def __getitem__(self, idx):
        record = self.records[idx]
        encoded = self.tokenizer(
            record["text"], max_length=self.max_len, padding="max_length",
            truncation=True, return_tensors="pt",
        )
        return {
            "input_ids": encoded["input_ids"].squeeze(0),
            "attention_mask": encoded["attention_mask"].squeeze(0),
            "labels": torch.tensor(LABEL_TO_ID[record["label"]], dtype=torch.long),
        }


def split_by_project(records):
    """Use five stratified group folds: 60% train, 20% validation, 20% test."""
    labels = np.asarray([LABEL_TO_ID[row["label"]] for row in records])
    groups = np.asarray([row["project_id"] for row in records])
    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    folds = list(splitter.split(np.zeros(len(records)), labels, groups))
    test_indices = folds[0][1]
    validation_indices = folds[1][1]
    train_indices = np.concatenate([fold[1] for fold in folds[2:]])
    partitions = {
        "train": [records[int(i)] for i in train_indices],
        "validation": [records[int(i)] for i in validation_indices],
        "test": [records[int(i)] for i in test_indices],
    }

    project_sets = {
        name: {row["project_id"] for row in rows}
        for name, rows in partitions.items()
    }
    if (project_sets["train"] & project_sets["validation"] or
            project_sets["train"] & project_sets["test"] or
            project_sets["validation"] & project_sets["test"]):
        raise ValueError("Project leakage detected between data partitions")
    for name, rows in partitions.items():
        found = {row["label"] for row in rows}
        if found != set(LABEL_NAMES):
            raise ValueError(f"{name} split does not contain all classes; found {sorted(found)}")
    return partitions


def set_seed(seed=SEED):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def evaluate(model, loader, device):
    model.eval()
    losses, labels, probabilities = [], [], []
    with torch.no_grad():
        for batch in loader:
            input_ids = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            target = batch["labels"].to(device)
            output = model(input_ids=input_ids, attention_mask=attention_mask, labels=target)
            losses.append(float(output.loss.item()))
            probabilities.extend(torch.softmax(output.logits, dim=1).cpu().numpy().tolist())
            labels.extend(target.cpu().numpy().tolist())
    if not labels:
        raise ValueError("Evaluation split is empty")
    y_true = np.asarray(labels)
    y_prob = np.asarray(probabilities)
    y_pred = y_prob.argmax(axis=1)
    metrics = {
        "loss": float(np.mean(losses)),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "y_true": y_true,
        "y_prob": y_prob,
        "y_pred": y_pred,
    }
    return metrics


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def train():
    set_seed()
    records = load_and_validate(DATA_FILE)
    counts = Counter(row["label"] for row in records)
    print(f"Loaded {len(records)} adjudicated project records")
    for name in LABEL_NAMES:
        print(f"  {name}: {counts[name]}")

    partitions = split_by_project(records)
    for name, rows in partitions.items():
        print(f"{name.title()}: {len(rows)} records from {len({r['project_id'] for r in rows})} projects")

    model_name = os.getenv("CARBONGUARD_BASE_MODEL", "distilbert-base-uncased")
    print(f"Loading pretrained base model: {model_name}")
    tokenizer = DistilBertTokenizerFast.from_pretrained(model_name)
    model = DistilBertForSequenceClassification.from_pretrained(
        model_name,
        num_labels=NUM_LABELS,
        id2label={i: name for i, name in enumerate(LABEL_NAMES)},
        label2id=LABEL_TO_ID,
    )
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)

    loaders = {
        name: DataLoader(
            CarbonDataset(rows, tokenizer), batch_size=BATCH_SIZE,
            shuffle=(name == "train"), num_workers=0,
        )
        for name, rows in partitions.items()
    }
    optimizer = AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=0.01)
    total_steps = len(loaders["train"]) * EPOCHS
    if total_steps == 0:
        raise ValueError("Training split produced no batches")
    scheduler = get_linear_schedule_with_warmup(
        optimizer, num_warmup_steps=max(1, total_steps // 10), num_training_steps=total_steps
    )

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    history = []
    best_macro_f1 = -1.0
    best_epoch = 0
    patience = 0
    for epoch in range(1, EPOCHS + 1):
        model.train()
        batch_losses = []
        for batch in loaders["train"]:
            optimizer.zero_grad(set_to_none=True)
            output = model(
                input_ids=batch["input_ids"].to(device),
                attention_mask=batch["attention_mask"].to(device),
                labels=batch["labels"].to(device),
            )
            output.loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            optimizer.step()
            scheduler.step()
            batch_losses.append(float(output.loss.item()))

        validation = evaluate(model, loaders["validation"], device)
        row = {
            "epoch": epoch,
            "step": epoch * len(loaders["train"]),
            "train_loss": float(np.mean(batch_losses)),
            "validation_loss": validation["loss"],
            "validation_accuracy": validation["accuracy"],
            "validation_macro_f1": validation["macro_f1"],
        }
        history.append(row)
        print(
            f"Epoch {epoch}/{EPOCHS}: train_loss={row['train_loss']:.4f}, "
            f"val_loss={row['validation_loss']:.4f}, "
            f"val_macro_f1={row['validation_macro_f1']:.3f}"
        )

        if validation["macro_f1"] > best_macro_f1:
            best_macro_f1 = validation["macro_f1"]
            best_epoch = epoch
            patience = 0
            model.save_pretrained(MODEL_DIR)
            tokenizer.save_pretrained(MODEL_DIR)
        else:
            patience += 1
            if patience >= EARLY_STOPPING_PATIENCE:
                print(f"Early stopping after epoch {epoch}; best checkpoint is epoch {best_epoch}.")
                break

    # Reload only the selected validation checkpoint before the held-out test.
    model = DistilBertForSequenceClassification.from_pretrained(str(MODEL_DIR)).to(device)
    test_result = evaluate(model, loaders["test"], device)
    y_true = test_result.pop("y_true")
    y_prob = test_result.pop("y_prob")
    y_pred = test_result.pop("y_pred")
    auc = roc_auc_score(y_true, y_prob, multi_class="ovr", average="macro", labels=list(range(NUM_LABELS)))
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    result = {
        "provenance": {
            "status": "measured",
            "synthetic": False,
            "model_name": model_name,
            "run_id": run_id,
            "dataset_sha256": sha256_file(DATA_FILE),
            "split": "heldout_test",
            "group_key": "project_id",
            "seed": SEED,
            "best_epoch": best_epoch,
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
        },
        "training_history": history,
        "classification_evaluation": {
            "label_names": list(LABEL_NAMES),
            "y_true": y_true.astype(int).tolist(),
            "y_prob": y_prob.astype(float).tolist(),
        },
        "heldout_metrics": {
            **test_result,
            "macro_auroc_ovr": float(auc),
            "confusion_matrix": confusion_matrix(y_true, y_pred, labels=range(NUM_LABELS)).tolist(),
            "classification_report": classification_report(
                y_true, y_pred, labels=range(NUM_LABELS), target_names=LABEL_NAMES,
                output_dict=True, zero_division=0,
            ),
        },
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    METRICS_FILE.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Held-out test: accuracy={test_result['accuracy']:.3f}, macro-F1={test_result['macro_f1']:.3f}, macro-AUROC={auc:.3f}")
    print(f"Measured metrics saved to {METRICS_FILE}")
    print(f"Selected checkpoint saved to {MODEL_DIR}")
    return result


if __name__ == "__main__":
    train()
