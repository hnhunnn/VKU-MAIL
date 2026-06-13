"""Evaluate PhoBERT email classifier on a labeled CSV dataset."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd
import torch
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.model_selection import train_test_split
from transformers import AutoModelForSequenceClassification, AutoTokenizer

VALID_LABELS = ("Urgent", "Info", "Spam")
LABEL_MAP = {0: "Urgent", 1: "Info", 2: "Spam"}
PROJECT_ROOT = Path(__file__).resolve().parent
MODEL_DIR = PROJECT_ROOT / "model"
DEFAULT_DATA_PATH = PROJECT_ROOT / "data" / "data_synthetic_1000.csv"

# Previous evaluation on data_processed.csv (for comparison section).
LEGACY_EVAL = {
    "dataset": "data_processed.csv",
    "labeled_samples": 141,
    "unlabeled_skipped": 59,
    "test_samples": 29,
    "accuracy": 75.86,
    "macro_f1": 0.7154,
    "weighted_f1": 0.7690,
    "note": "Real emails; many unlabeled rows; class imbalance (Info=23).",
}


def normalize_label(raw: str) -> str | None:
    if pd.isna(raw):
        return None
    value = str(raw).strip()
    if not value:
        return None
    title = value.title()
    if title in VALID_LABELS:
        return title
    upper = value.upper()
    if upper == "URGENT":
        return "Urgent"
    if upper == "INFO":
        return "Info"
    if upper == "SPAM":
        return "Spam"
    return None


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
        if str(value).startswith("LABEL_"):
            resolved[idx] = LABEL_MAP.get(idx, "Info")
        else:
            resolved[idx] = str(value)
    return resolved or LABEL_MAP


def predict_batch(
    texts: list[str],
    tokenizer,
    model,
    label_map: dict[int, str],
) -> list[str]:
    predictions: list[str] = []
    batch_size = 16
    for start in range(0, len(texts), batch_size):
        batch = texts[start : start + batch_size]
        inputs = tokenizer(
            batch,
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=256,
        )
        with torch.no_grad():
            outputs = model(**inputs)
        probs = torch.nn.functional.softmax(outputs.logits, dim=-1)
        indices = torch.argmax(probs, dim=-1).tolist()
        predictions.extend(label_map.get(idx, "Info") for idx in indices)
    return predictions


def load_dataset(data_path: Path) -> pd.DataFrame:
    df = pd.read_csv(data_path)
    df["Label"] = df["Label"].map(normalize_label)
    df = df.dropna(subset=["Label"]).copy()
    df["text"] = df.apply(build_input_text, axis=1)
    df = df[df["text"].str.len() > 0]
    return df


def build_notes(data_path: Path, unlabeled_count: int) -> list[str]:
    if "synthetic" in data_path.name.lower():
        return [
            "- Synthetic training dataset with balanced classes (`Urgent`, `Info`, `Spam`).",
            "- Input text uses `Body_Cleaned` (fallback: `Subject_Cleaned`, `Body`, `Subject`).",
            "- This is the primary metric to report because the model was trained on this data.",
            "",
        ]
    return [
        "- Real email dataset; rows without `Label` were excluded from evaluation.",
        f"- Unlabeled rows skipped: **{unlabeled_count}**.",
        "- Class imbalance remains; `Info` has fewer samples than other classes.",
        "",
    ]


def format_report(
    y_true: list[str],
    y_pred: list[str],
    split_name: str,
    data_path: Path,
    sample_count: int,
    unlabeled_count: int,
    include_comparison: bool,
    current_accuracy: float,
    current_macro_f1: float,
    current_weighted_f1: float,
    test_count: int,
) -> str:
    accuracy = accuracy_score(y_true, y_pred) * 100
    macro_f1 = f1_score(y_true, y_pred, labels=list(VALID_LABELS), average="macro")
    weighted_f1 = f1_score(y_true, y_pred, labels=list(VALID_LABELS), average="weighted")
    report = classification_report(
        y_true,
        y_pred,
        labels=list(VALID_LABELS),
        digits=4,
        zero_division=0,
    )
    matrix = confusion_matrix(y_true, y_pred, labels=list(VALID_LABELS))

    lines = [
        f"# PhoBERT Model Evaluation ({split_name})",
        "",
        "## Dataset",
        f"- Source: `{data_path.name}`",
        f"- Path: `{data_path.as_posix()}`",
        f"- Labeled samples used: **{sample_count}**",
        f"- Unlabeled rows skipped: **{unlabeled_count}**",
        f"- Test samples: **{test_count}**",
        f"- Input: `Body_Cleaned` (training-aligned)",
        "",
        "## Overall Metrics",
        f"- Accuracy: **{accuracy:.2f}%**",
        f"- Macro F1: **{macro_f1:.4f}**",
        f"- Weighted F1: **{weighted_f1:.4f}**",
        "",
        "## Per-class Report",
        "```text",
        report.strip(),
        "```",
        "",
        "## Confusion Matrix",
        "",
        "Rows = actual, columns = predicted (`Urgent`, `Info`, `Spam`).",
        "",
        "```text",
        "              Urgent  Info  Spam",
    ]
    for label, row in zip(VALID_LABELS, matrix):
        lines.append(f"{label:>12}  {row[0]:>6}  {row[1]:>4}  {row[2]:>4}")
    lines.append("```")
    lines.append("")
    lines.extend(["## Notes", ""])
    lines.extend(build_notes(data_path, unlabeled_count))

    if include_comparison:
        lines.extend(
            [
                "## Dataset Comparison",
                "",
                "| Dataset | Labeled samples | Test samples | Accuracy | Macro F1 | Note |",
                "|---------|-----------------|--------------|----------|----------|------|",
                f"| `{LEGACY_EVAL['dataset']}` | {LEGACY_EVAL['labeled_samples']} | "
                f"{LEGACY_EVAL['test_samples']} | {LEGACY_EVAL['accuracy']:.2f}% | "
                f"{LEGACY_EVAL['macro_f1']:.4f} | {LEGACY_EVAL['note']} |",
                f"| `{data_path.name}` | {sample_count} | {test_count} | "
                f"{current_accuracy:.2f}% | {current_macro_f1:.4f} | "
                "Synthetic training set; balanced classes. |",
                "",
                "**Primary metric for thesis/demo:** results on `data_synthetic_1000.csv`.",
                "",
            ]
        )

    return "\n".join(lines)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate PhoBERT on a labeled email dataset.")
    parser.add_argument(
        "--data-path",
        type=Path,
        default=DEFAULT_DATA_PATH,
        help="Path to CSV dataset (default: data/data_synthetic_1000.csv)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "docs" / "MODEL_EVAL.md",
        help="Path to write markdown report",
    )
    parser.add_argument(
        "--no-comparison",
        action="store_true",
        help="Skip dataset comparison section in the report",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    data_path = args.data_path if args.data_path.is_absolute() else PROJECT_ROOT / args.data_path

    if not MODEL_DIR.exists():
        print(f"Model directory not found: {MODEL_DIR}", file=sys.stderr)
        return 1
    if not data_path.exists():
        print(f"Dataset not found: {data_path}", file=sys.stderr)
        return 1

    raw_df = pd.read_csv(data_path)
    unlabeled_count = int(raw_df["Label"].map(normalize_label).isna().sum())

    df = load_dataset(data_path)
    if df.empty:
        print("No labeled samples available for evaluation.", file=sys.stderr)
        return 1

    print(f"Loaded {len(df)} labeled samples (skipped {unlabeled_count} unlabeled rows).")
    print("Label distribution:")
    print(df["Label"].value_counts().to_string())
    print()

    tokenizer = AutoTokenizer.from_pretrained(str(MODEL_DIR))
    model = AutoModelForSequenceClassification.from_pretrained(str(MODEL_DIR))
    label_map = resolve_label_map(model)

    texts = df["text"].tolist()
    labels = df["Label"].tolist()

    if len(df) >= 10:
        train_texts, test_texts, train_labels, test_labels = train_test_split(
            texts,
            labels,
            test_size=0.2,
            random_state=42,
            stratify=labels,
        )
        _ = train_texts, train_labels
        eval_texts, eval_labels = test_texts, test_labels
        split_name = "Stratified 80/20 hold-out test set"
    else:
        eval_texts, eval_labels = texts, labels
        split_name = "Full labeled dataset (too few rows for split)"

    print(f"Evaluating on {len(eval_texts)} samples ({split_name})...")
    predictions = predict_batch(eval_texts, tokenizer, model, label_map)

    accuracy = accuracy_score(eval_labels, predictions) * 100
    macro_f1 = f1_score(eval_labels, predictions, labels=list(VALID_LABELS), average="macro")
    weighted_f1 = f1_score(eval_labels, predictions, labels=list(VALID_LABELS), average="weighted")

    include_comparison = (
        not args.no_comparison and "synthetic" in data_path.name.lower()
    )

    report_md = format_report(
        eval_labels,
        predictions,
        split_name=split_name,
        data_path=data_path,
        sample_count=len(df),
        unlabeled_count=unlabeled_count,
        include_comparison=include_comparison,
        current_accuracy=accuracy,
        current_macro_f1=macro_f1,
        current_weighted_f1=weighted_f1,
        test_count=len(eval_texts),
    )
    print(report_md)

    output_path = args.output if args.output.is_absolute() else PROJECT_ROOT / args.output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report_md, encoding="utf-8")
    print(f"\nSaved report to {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
