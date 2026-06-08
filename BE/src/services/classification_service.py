from pathlib import Path
from typing import Dict, Tuple

import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

_tokenizer = None
_model = None
_model_checked = False
_label_map: Dict[int, str] = {0: "Urgent", 1: "Info", 2: "Spam"}


def _project_root() -> Path:
    return Path(__file__).resolve().parents[3]


def _resolve_label_map(model) -> Dict[int, str]:
    id2label = getattr(model.config, "id2label", None) or {}
    if not id2label:
        return _label_map

    resolved: Dict[int, str] = {}
    for key, value in id2label.items():
        idx = int(key)
        if str(value).startswith("LABEL_"):
            resolved[idx] = _label_map.get(idx, "Info")
        else:
            resolved[idx] = str(value)
    return resolved or _label_map


def _load_model_once() -> None:
    global _tokenizer, _model, _model_checked, _label_map
    if _model_checked:
        return

    model_dir = _project_root() / "model"
    if not model_dir.exists():
        _model_checked = True
        return

    try:
        _tokenizer = AutoTokenizer.from_pretrained(str(model_dir))
        _model = AutoModelForSequenceClassification.from_pretrained(str(model_dir))
        _label_map = _resolve_label_map(_model)
    except Exception:
        _tokenizer = None
        _model = None
    finally:
        _model_checked = True


def predict_label(text: str) -> Tuple[str, float]:
    _load_model_once()
    if _tokenizer is None or _model is None:
        return "Info", 0.0

    inputs = _tokenizer(
        text,
        return_tensors="pt",
        padding=True,
        truncation=True,
        max_length=256,
    )
    with torch.no_grad():
        outputs = _model(**inputs)
    probs = torch.nn.functional.softmax(outputs.logits, dim=-1)
    idx = torch.argmax(probs, dim=-1).item()
    label = _label_map.get(idx, "Info")
    confidence = float(probs[0][idx].item() * 100)
    return label, confidence
