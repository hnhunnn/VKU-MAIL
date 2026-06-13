# PhoBERT Model Evaluation (Stratified 80/20 hold-out test set)

## Dataset
- Source: `data_synthetic_1000.csv`
- Path: `D:/NCKH_DATA/vku-auto-email/data/data_synthetic_1000.csv`
- Labeled samples used: **1000**
- Unlabeled rows skipped: **0**
- Test samples: **200**
- Input: `Body_Cleaned` (training-aligned)

## Overall Metrics
- Accuracy: **78.00%**
- Macro F1: **0.7538**
- Weighted F1: **0.7484**

## Per-class Report
```text
precision    recall  f1-score   support

      Urgent     0.7340    0.9857    0.8415        70
        Info     1.0000    0.3857    0.5567        70
        Spam     0.7595    1.0000    0.8633        60

    accuracy                         0.7800       200
   macro avg     0.8312    0.7905    0.7538       200
weighted avg     0.8348    0.7800    0.7484       200
```

## Confusion Matrix

Rows = actual, columns = predicted (`Urgent`, `Info`, `Spam`).

```text
              Urgent  Info  Spam
      Urgent      69     0     1
        Info      25    27    18
        Spam       0     0    60
```

## Notes

- Synthetic training dataset with balanced classes (`Urgent`, `Info`, `Spam`).
- Input text uses `Body_Cleaned` (fallback: `Subject_Cleaned`, `Body`, `Subject`).
- This is the primary metric to report because the model was trained on this data.

## Dataset Comparison

| Dataset | Labeled samples | Test samples | Accuracy | Macro F1 | Note |
|---------|-----------------|--------------|----------|----------|------|
| `data_processed.csv` | 141 | 29 | 75.86% | 0.7154 | Real emails; many unlabeled rows; class imbalance (Info=23). |
| `data_synthetic_1000.csv` | 1000 | 200 | 78.00% | 0.7538 | Synthetic training set; balanced classes. |

**Primary metric for thesis/demo:** results on `data_synthetic_1000.csv`.
