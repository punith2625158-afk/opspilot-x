"""Deterministic synthetic evaluation; no external traffic or production claims."""
import json
import random
import time
from statistics import median

from ml.classifier import analyze, clear_model_cache


def metrics(rows):
    tp = sum(y and p for y, p in rows)
    fp = sum(not y and p for y, p in rows)
    fn = sum(y and not p for y, p in rows)
    tn = sum(not y and not p for y, p in rows)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": round(precision, 4), "recall": round(recall, 4),
        "f1": round(2 * precision * recall / (precision + recall), 4)
        if precision + recall else 0.0,
    }


def evaluate(seed=42):
    clear_model_cache()
    rng = random.Random(seed)
    rows = {"fixed_threshold": [], "robust_mad": [], "isolation_forest": []}
    durations = []
    cold_durations = []
    warm_durations = []
    abstentions = 0
    # Each workload receives its own earlier training window.
    for center, jitter, err, spread in [
        (100, 8, 0.005, 0.001),
        (240, 25, 0.012, 0.003),
        (420, 45, 0.025, 0.006),
        (70, 2, 0.002, 0.0004),
    ]:
        def point():
            return (max(0.0, rng.gauss(center, jitter)),
                    min(1.0, max(0.0, rng.gauss(err, spread))))

        history = [point() for _ in range(64)]
        centers = [median(x[i] for x in history) for i in range(2)]
        scales = [max(floor, 1.4826 * median(abs(x[i] - centers[i])
                  for x in history)) for i, floor in enumerate((5.0, 0.001))]
        samples = [(point(), False) for _ in range(12)]
        # Separate held-out anomaly classes: latency, errors, joint and mild.
        for i in range(12):
            latency, errors = point()
            if i % 4 in (0, 2, 3):
                latency += max(30, jitter * (3 if i % 4 == 3 else 8))
            if i % 4 in (1, 2):
                errors = min(1.0, errors + max(0.008, spread * 8))
            samples.append(((latency, errors), True))
        rng.shuffle(samples)
        for index, (sample, label) in enumerate(samples):
            start = time.perf_counter()
            result = analyze(sample, history)
            elapsed = (time.perf_counter() - start) * 1000
            durations.append(elapsed)
            (cold_durations if index == 0 else warm_durations).append(elapsed)
            if result["status"] != "scored":
                abstentions += 1
            rows["isolation_forest"].append((label, result["assessment"] == "anomalous"))
            rows["fixed_threshold"].append((label, sample[0] > 500 or sample[1] > 0.05))
            rows["robust_mad"].append((label, any(
                (sample[i] - centers[i]) / scales[i] >= 3 for i in range(2))))
    durations.sort()
    return {
        "dataset": "synthetic, four service regimes, balanced labels",
        "seed": seed, "samples": len(durations), "abstentions": abstentions,
        "metrics": {name: metrics(values) for name, values in rows.items()},
        "scorer_latency_ms": {
            "p50": round(median(durations), 2),
            "p95": round(durations[(95 * len(durations) + 99) // 100 - 1], 2),
        },
        "cold_fit_p50_ms": round(median(cold_durations), 2),
        "warm_score_p50_ms": round(median(warm_durations), 2),
        "limitations": "Synthetic labels and four repeated fixed baselines; no production accuracy or throughput inference.",
    }


def test_synthetic_benchmark(capsys):
    report = evaluate()
    assert report["samples"] == 96
    assert report["abstentions"] == 0
    for result in report["metrics"].values():
        assert result["tp"] + result["fn"] == 48
        assert result["tn"] + result["fp"] == 48
        assert 0 <= result["f1"] <= 1
    with capsys.disabled():
        print("\nOpsPilot synthetic benchmark: " + json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2, sort_keys=True))
