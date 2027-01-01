def compute_metrics(tp: int, fp: int, fn: int, tn: int) -> dict:
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    acc = (tp + tn) / max(1, tp + fp + fn + tn)
    return {"accuracy": round(acc, 4), "precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4)}
