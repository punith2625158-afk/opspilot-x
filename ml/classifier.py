"""Bounded advisory anomaly detection, trained only on earlier baseline samples."""
from statistics import median
from sklearn.ensemble import IsolationForest

MIN_HISTORY = 20
MAX_HISTORY = 128
MODEL = "isolation-forest-v1"


def analyze(current: tuple[float, float], history: list[tuple[float, float]]) -> dict:
    n = len(history)
    if n < MIN_HISTORY:
        return {"status": "insufficient_history", "model": MODEL, "baseline_count": n,
                "minimum_history": MIN_HISTORY, "assessment": None, "score": None, "signals": []}
    if n > MAX_HISTORY:
        raise ValueError("Baseline exceeds supported window")
    forest = IsolationForest(n_estimators=64, max_samples=n, contamination="auto",
                             random_state=42, n_jobs=1).fit(history)
    score = float(forest.decision_function([current])[0])
    signals = []
    for i, (metric, floor) in enumerate((("latency", 5.0), ("errors", 0.001))):
        baseline = [sample[i] for sample in history]
        center = median(baseline)
        scale = max(floor, 1.4826 * median(abs(x - center) for x in baseline))
        deviation = (current[i] - center) / scale
        if deviation >= 3:
            signals.append({"metric": metric, "observed": current[i], "baseline_median": center,
                            "robust_deviation": round(deviation, 2)})
    assessment = "anomalous" if signals and (
        score < 0 or any(s["robust_deviation"] >= 6 for s in signals)
    ) else "not_flagged"
    return {"status": "scored", "model": MODEL, "baseline_count": n,
            "assessment": assessment, "score": round(score, 6), "signals": signals}
