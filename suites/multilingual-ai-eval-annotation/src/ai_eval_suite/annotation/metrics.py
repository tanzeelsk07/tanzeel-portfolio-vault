"""Classification metrics upgraded from legacy ai-12/metrics.py."""

from __future__ import annotations

import math


def compute_confusion_metrics(tp: int, fp: int, fn: int, tn: int) -> dict[str, float]:
    """Compute accuracy, precision, recall, F1, balanced accuracy, and MCC."""
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    specificity = tn / (tn + fp) if (tn + fp) else 0.0
    f1 = (2.0 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    total = max(1, tp + fp + fn + tn)
    acc = (tp + tn) / total
    bal_acc = 0.5 * (recall + specificity)
    mcc_denom = math.sqrt(max(0.0, float((tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))))
    mcc = ((tp * tn) - (fp * fn)) / mcc_denom if mcc_denom > 0.0 else 0.0
    return {
        "accuracy": round(acc, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "balanced_accuracy": round(bal_acc, 4),
        "mcc": round(mcc, 4),
    }
