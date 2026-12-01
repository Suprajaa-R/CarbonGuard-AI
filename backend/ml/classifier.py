"""
Carbon Evidence Classifier — Inference Service
===============================================
Optional project-level evidence outcome classifier. This experimental model is not
currently used by the verification agents; the rule-based/RAG pipeline is separate.

Classes:
  0 → complete           ✅ All evidence present and consistent
  1 → incomplete         ❌ Missing required evidence
  2 → contradictory      ⚠️  Conflicting numbers/dates across documents
  3 → satellite_mismatch ⚠️  Document area ≠ satellite-measured area
"""

from __future__ import annotations
from pathlib import Path
from typing import Any, Dict

MODEL_DIR   = Path(__file__).parent / "carbonguard_classifier"
LABEL_NAMES = ["complete", "incomplete", "contradictory", "satellite_mismatch"]
MAX_LEN     = 384

_tokenizer = None
_model = None
_device = None
_torch = None
_label_names = None


def _load():
    global _tokenizer, _model, _device, _torch, _label_names
    if _model is not None:
        return  # already loaded

    if not MODEL_DIR.exists():
        raise FileNotFoundError(
            f"Trained model not found at {MODEL_DIR}. "
            "A reviewed training dataset is required before backend/ml/train_classifier.py can run."
        )

    try:
        import torch
        from transformers import DistilBertTokenizerFast, DistilBertForSequenceClassification
    except ImportError as exc:
        raise RuntimeError(
            "Classifier inference requires the optional model dependencies in requirements-ml.txt"
        ) from exc

    _torch = torch
    _device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    _tokenizer = DistilBertTokenizerFast.from_pretrained(str(MODEL_DIR))
    _model = DistilBertForSequenceClassification.from_pretrained(str(MODEL_DIR))
    config_labels = getattr(_model.config, "id2label", {}) or {}
    configured = [config_labels.get(i, config_labels.get(str(i))) for i in range(_model.config.num_labels)]
    if any(not name or str(name).startswith("LABEL_") for name in configured):
        configured = list(LABEL_NAMES)
    configured = [str(name).lower() for name in configured]
    if len(configured) != _model.config.num_labels or set(configured) != set(LABEL_NAMES):
        raise ValueError(
            f"Classifier label mapping {configured} does not match supported labels {LABEL_NAMES}"
        )
    _label_names = configured
    _model.to(_device)
    _model.eval()


def predict(text: str) -> Dict:
    """
    Classify a carbon project text description.

    Returns:
        {
            "label":      "complete" | "incomplete" | "contradictory" | "satellite_mismatch",
            "label_id":   0 | 1 | 2 | 3,
            "confidence": 0.0–1.0,
            "scores":     {label_name: probability, ...},
            "model":      "distilbert-carbonguard"
        }
    """
    if not isinstance(text, str) or not text.strip():
        raise ValueError("text must be a non-empty project evidence summary")
    _load()

    inputs = _tokenizer(
        text,
        max_length=MAX_LEN,
        padding="max_length",
        truncation=True,
        return_tensors="pt",
    )
    input_ids      = inputs["input_ids"].to(_device)
    attention_mask = inputs["attention_mask"].to(_device)

    with _torch.no_grad():
        logits = _model(input_ids=input_ids, attention_mask=attention_mask).logits

    probs    = _torch.softmax(logits, dim=1).squeeze(0).tolist()
    label_id = int(_torch.argmax(logits, dim=1).item())

    return {
        "label":      _label_names[label_id],
        "label_id":   label_id,
        "confidence": round(probs[label_id], 4),
        "scores": {
            name: round(prob, 4)
            for name, prob in zip(_label_names, probs)
        },
        "model": "distilbert-carbonguard",
    }


def is_model_available() -> bool:
    """True only when a complete local checkpoint and tokenizer are present."""
    required = ("config.json",)
    has_weights = any((MODEL_DIR / name).is_file() for name in ("model.safetensors", "pytorch_model.bin"))
    has_tokenizer = any((MODEL_DIR / name).is_file() for name in ("tokenizer.json", "vocab.txt"))
    return MODEL_DIR.is_dir() and all((MODEL_DIR / name).is_file() for name in required) and has_weights and has_tokenizer


if __name__ == "__main__":
    # Quick smoke test
    test_cases = [
        ("COMPLETE",
         "Project area 85 ha. GPS 9.92N 76.26E. All 6 evidence categories verified. "
         "Satellite NDVI consistent with documents. No inconsistencies detected."),

        ("INCOMPLETE",
         "Carbon project submitted. No monitoring report. No land deed. "
         "No baseline data. Only project proposal uploaded."),

        ("CONTRADICTORY",
         "Proposal states 200 ha. Monitoring report states 145 ha. "
         "Date overlap only 62%. GPS coordinates differ by 0.15 degrees."),

        ("SATELLITE_MISMATCH",
         "Documents claim 60 ha restoration. Satellite NDVI analysis "
         "shows only 38 ha of vegetation change. Discrepancy: 22 ha."),
    ]

    print("Loading model …")
    for expected, text in test_cases:
        result = predict(text)
        status = "✅" if result["label"].upper() == expected else "❌"
        print(f"{status} Expected: {expected:22s} | Got: {result['label']:22s} "
              f"| Conf: {result['confidence']:.1%}")
