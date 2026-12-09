#!/usr/bin/env python3
"""Evaluate archived AI-target ranker predictions against new human preferences.

Produces aggregate-only results. Keep raw human annotation files private.
Does not train models or infer A/B ordering from a C-only three-way winner.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

MODELS = ("B1", "B2", "M1", "M2")


def rows(path):
    with Path(path).open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def key(row):
    return (row["family_id"], row["audience"], row["phrasing"])


def quantile(values, fraction):
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(fraction * (len(ordered) - 1))))
    return ordered[index]


def exact_mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, k) for k in range(min(b, c) + 1)) / 2 ** n)


def evaluate(varun_path, dev_path, prediction_path):
    human = rows(varun_path) + rows(dev_path)
    human_by_key = {}
    for row in human:
        context = key(row)
        if context in human_by_key:
            raise ValueError("Duplicate human context: " + repr(context))
        human_by_key[context] = row

    predictions = defaultdict(dict)
    for row in rows(prediction_path):
        if (row["left_id"], row["right_id"]) != ("A", "B"):
            raise ValueError("Expected fixed A/B comparisons")
        context = key(row)
        model = row["model"]
        if model in predictions[context]:
            raise ValueError("Duplicate model prediction: " + repr((context, model)))
        predictions[context][model] = row["prediction"]

    joined = [(context, human_by_key[context])
              for context in sorted(predictions) if context in human_by_key]
    counts = Counter()
    evaluated = []
    for context, human_row in joined:
        counts["human_test_contexts"] += 1
        choice = human_row["preferred_candidate_id"]
        rationale = human_row["decision_rationale"]
        if choice in ("A", "B", "C") and "equally preferred" in rationale.casefold():
            counts["ambiguous_excluded"] += 1
            continue
        if choice not in ("A", "B") or human_row["tied_candidate_ids"]:
            counts["unordered_or_non_strict_excluded"] += 1
            continue
        model_predictions = predictions[context]
        if set(model_predictions) != set(MODELS):
            raise ValueError("Missing model prediction: " + repr(context))
        correctness = {
            model: int(
                ("A" if model_predictions[model] == "left"
                 else "B" if model_predictions[model] == "right"
                 else "tie") == choice
            )
            for model in MODELS
        }
        evaluated.append((context[0], correctness))
        counts["strict_ab_eligible"] += 1

    families = sorted({family for family, _ in evaluated})
    by_family = {family: [result for f, result in evaluated if f == family]
                 for family in families}
    rng = random.Random(731)
    draws = [[rng.choice(families) for _ in families] for _ in range(10000)] if families else []

    model_stats = {}
    for model in MODELS:
        successes = sum(result[model] for _, result in evaluated)
        n = len(evaluated)
        bootstrap = []
        for draw in draws:
            sampled = [record for f in draw for record in by_family[f]]
            bootstrap.append(sum(record[model] for record in sampled) / len(sampled))
        model_stats[model] = {
            "correct": successes,
            "eligible": n,
            "agreement": successes / n if n else None,
            "family_bootstrap_95pct": [
                quantile(bootstrap, 0.025), quantile(bootstrap, 0.975)
            ] if bootstrap else None,
        }

    m1_only = sum(int(r["M1"] and not r["M2"]) for _, r in evaluated)
    m2_only = sum(int(r["M2"] and not r["M1"]) for _, r in evaluated)
    return {
        "scope": "Post hoc single-reviewer human transfer diagnostic; no refitting",
        "source_sha256": {
            "varun_preferences": digest(varun_path),
            "dev_preferences": digest(dev_path),
            "archived_predictions": digest(prediction_path),
        },
        "human_annotation_coverage": {
            "families": len({r["family_id"] for r in human}),
            "contexts": len(human_by_key),
        },
        "test_evaluation": {
            "test_families_with_human_labels": len({c[0] for c, _ in joined}),
            **counts,
            "models": model_stats,
            "m1_vs_m2": {
                "m1_only_correct": m1_only,
                "m2_only_correct": m2_only,
                "mcnemar_exact_p": exact_mcnemar(m1_only, m2_only),
            },
        },
        "limitations": [
            "Only archived test predictions are evaluated; no new training or 54-family model score is claimed.",
            "C-only, tied or contradictory preferences do not establish an A/B ordering.",
            "One human reviewer per context; no independent adjudication or frozen release.",
            "This diagnostic is not JRA, SC or an estimate of human accuracy on the full dataset.",
            "Small and selectively eligible test subset; cluster-bootstrap intervals do not validate the labels.",
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--varun-preferences", default="pilot/varun/preferences.csv")
    parser.add_argument("--dev-preferences", required=True)
    parser.add_argument("--predictions", default="results/exploratory/predictions.csv")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    result = evaluate(args.varun_preferences, args.dev_preferences, args.predictions)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result["test_evaluation"], indent=2))


if __name__ == "__main__":
    main()
