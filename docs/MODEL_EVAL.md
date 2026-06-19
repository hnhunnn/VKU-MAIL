# PhoBERT Model Evaluation (Stratified 80/20 hold-out test set)

## Dataset
- Source: `data_synthetic_4000.csv`
- Path: `D:/NCKH_DATA/vku-auto-email/data/data_synthetic_4000.csv`
- Labeled samples used: **4000**
- Unlabeled rows skipped: **0**
- Test samples: **800**
- Input: `Body_Cleaned` (training-aligned)

## Overall Metrics
- Accuracy: **79.88%**
- Macro F1: **0.7800**
- Weighted F1: **0.7746**

## Per-class Report
```text
precision    recall  f1-score   support

      Urgent     0.7412    0.9821    0.8449       280
        Info     0.9688    0.4429    0.6078       280
        Spam     0.7973    1.0000    0.8872       240

    accuracy                         0.7987       800
   macro avg     0.8358    0.8083    0.7800       800
weighted avg     0.8377    0.7987    0.7746       800
```

## Confusion Matrix

Rows = actual, columns = predicted (`Urgent`, `Info`, `Spam`).

```text
              Urgent  Info  Spam
      Urgent     275     4     1
        Info      96   124    60
        Spam       0     0   240
```

## Notes

- Synthetic training dataset with balanced classes (`Urgent`, `Info`, `Spam`).
- Input text uses `Body_Cleaned` (fallback: `Subject_Cleaned`, `Body`, `Subject`).
- This is the primary metric to report because the model was trained on this data.

## Dataset Comparison

| Dataset | Labeled samples | Test samples | Accuracy | Macro F1 | Note |
|---------|-----------------|--------------|----------|----------|------|
| `data_processed.csv` | 141 | 29 | 75.86% | 0.7154 | Real emails; many unlabeled rows; class imbalance (Info=23). |
| `data_synthetic_4000.csv` | 4000 | 800 | 79.88% | 0.7800 | Synthetic training set; balanced classes. |

**Primary metric for thesis/demo:** results on `data_synthetic_4000.csv`.
