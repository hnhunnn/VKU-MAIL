"""Visualize PhoBERT evaluation with Pandas + Matplotlib (Python Ch.6–7).

Outputs:
  docs/figures/label_distribution.png
  docs/figures/confusion_matrix.png

Usage:
  pip install pandas matplotlib scikit-learn torch transformers
  python docs/visualize_model_eval.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import torch
from sklearn.metrics import confusion_matrix
from sklearn.model_selection import train_test_split
from transformers import AutoModelForSequenceClassification, AutoTokenizer

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = PROJECT_ROOT / "model"
DATA_PATH = PROJECT_ROOT / "data" / "data_synthetic_4000.csv"
FIG_DIR = PROJECT_ROOT / "docs" / "figures"

VALID_LABELS = ("Urgent", "Info", "Spam")
LABEL_MAP = {0: "Urgent", 1: "Info", 2: "Spam"}
COLORS = {"Urgent": "#ef4444", "Info": "#3b82f6", "Spam": "#8b5cf6"}


def normalize_label(raw: str) -> str | None:
    if pd.isna(raw):
        return None
    value = str(raw).strip().title()
    return value if value in VALID_LABELS else None


def build_input_text(row: pd.Series) -> str:
    for field in ("Body_Cleaned", "Body", "Subject_Cleaned", "Subject"):
        value = row.get(field)
        if pd.notna(value) and str(value).strip():
            return str(value).strip()
    return ""


def resolve_label_map(model) -> dict[int, str]:
    id2label = getattr(model.config, "id2label", None) or {}
    if not id2label:
        return LABEL_MAP
    resolved: dict[int, str] = {}
    for key, value in id2label.items():
        idx = int(key)
        resolved[idx] = LABEL_MAP.get(idx, "Info") if str(value).startswith("LABEL_") else str(value)
    return resolved or LABEL_MAP


def predict_batch(texts: list[str], tokenizer, model, label_map: dict[int, str]) -> list[str]:
    predictions: list[str] = []
    for start in range(0, len(texts), 16):
        batch = texts[start : start + 16]
        inputs = tokenizer(batch, return_tensors="pt", padding=True, truncation=True, max_length=256)
        with torch.no_grad():
            outputs = model(**inputs)
        indices = torch.argmax(outputs.logits, dim=-1).tolist()
        predictions.extend(label_map.get(idx, "Info") for idx in indices)
    return predictions


def plot_label_distribution(df: pd.DataFrame, output: Path) -> None:
    counts = df["Label"].value_counts().reindex(VALID_LABELS, fill_value=0)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    bars = ax.bar(
        counts.index,
        counts.values,
        color=[COLORS[label] for label in counts.index],
        edgecolor="white",
        linewidth=0.8,
    )
    ax.set_title("Phân bố nhãn email (dataset training)", fontsize=13, fontweight="bold", pad=12)
    ax.set_xlabel("Nhãn PhoBERT")
    ax.set_ylabel("Số lượng mẫu")
    ax.grid(axis="y", alpha=0.25, linestyle="--")
    for bar, value in zip(bars, counts.values):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 8, str(int(value)), ha="center", fontsize=10)
    fig.tight_layout()
    fig.savefig(output, dpi=150, bbox_inches="tight")
    plt.close(fig)


def plot_confusion_matrix(y_true: list[str], y_pred: list[str], output: Path) -> None:
    matrix = confusion_matrix(y_true, y_pred, labels=list(VALID_LABELS))
    fig, ax = plt.subplots(figsize=(6, 5))
    im = ax.imshow(matrix, cmap="Blues")
    ax.set_xticks(range(len(VALID_LABELS)), labels=VALID_LABELS)
    ax.set_yticks(range(len(VALID_LABELS)), labels=VALID_LABELS)
    ax.set_xlabel("Dự đoán (predicted)")
    ax.set_ylabel("Thực tế (actual)")
    ax.set_title("Confusion matrix — PhoBERT (test set 20%)", fontsize=12, fontweight="bold", pad=10)
    for i in range(matrix.shape[0]):
        for j in range(matrix.shape[1]):
            color = "white" if matrix[i, j] > matrix.max() * 0.55 else "#1e293b"
            ax.text(j, i, str(matrix[i, j]), ha="center", va="center", color=color, fontsize=12, fontweight="bold")
    fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    fig.tight_layout()
    fig.savefig(output, dpi=150, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    if not DATA_PATH.exists():
        print(f"Dataset not found: {DATA_PATH}", file=sys.stderr)
        return 1
    if not MODEL_DIR.exists():
        print(f"Model not found: {MODEL_DIR}", file=sys.stderr)
        return 1

    FIG_DIR.mkdir(parents=True, exist_ok=True)

    raw = pd.read_csv(DATA_PATH)
    raw["Label"] = raw["Label"].map(normalize_label)
    df = raw.dropna(subset=["Label"]).copy()
    df["text"] = df.apply(build_input_text, axis=1)
    df = df[df["text"].str.len() > 0]

    dist_path = FIG_DIR / "label_distribution.png"
    plot_label_distribution(df, dist_path)
    print(f"Saved {dist_path}")

    tokenizer = AutoTokenizer.from_pretrained(str(MODEL_DIR))
    model = AutoModelForSequenceClassification.from_pretrained(str(MODEL_DIR))
    label_map = resolve_label_map(model)

    texts = df["text"].tolist()
    labels = df["Label"].tolist()
    _, test_texts, _, test_labels = train_test_split(
        texts, labels, test_size=0.2, random_state=42, stratify=labels
    )
    predictions = predict_batch(test_texts, tokenizer, model, label_map)

    cm_path = FIG_DIR / "confusion_matrix.png"
    plot_confusion_matrix(test_labels, predictions, cm_path)
    print(f"Saved {cm_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
