#!/usr/bin/env python3
"""Write 300 distinct HindiPRAG families without touching the validated 200."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from distinct300_rows_a import ROWS as ROWS_A
from distinct300_rows_b import ROWS as ROWS_B
from distinct300_rows_c import ROWS as ROWS_C

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "distinct300"
DEVANAGARI = re.compile(r"[\u0900-\u097F]")
STOP = {
    "a", "an", "the", "to", "for", "of", "and", "or", "not", "with", "on", "in",
    "at", "by", "from", "your", "you", "that", "this", "is", "are", "be", "it",
    "after", "before", "because", "than", "rather", "instead", "only", "whether",
}

FRAMES = {
    "ask": ("Ask your {rel} {core}.", "Please ask your {rel} {para}."),
    "tell": ("Tell your {rel} {core}.", "Let your {rel} know {para}."),
    "confirm": ("Confirm with your {rel} {core}.", "Check with your {rel} {para}."),
    "sorry": ("Apologize to your {rel} and {core}.", "Say sorry to your {rel} and {para}."),
    "warn": ("Warn your {rel} that {core}.", "Alert your {rel} that {para}."),
    "offer": ("Tell your {rel} you can {core}.", "Let your {rel} know you can {para}."),
    "no": ("Tell your {rel} that you cannot {core}.", "Explain to your {rel} that {para}."),
    "remind": ("Remind your {rel} {core}.", "Give your {rel} a reminder {para}."),
    "thanks": ("Thank your {rel} for {core}.", "Thank your {rel} because {para}."),
    "fix": ("Correct your {rel}: {core}.", "Give your {rel} the right detail, that {para}."),
    "permit": ("Ask your {rel} for permission {core}.", "Ask your {rel} to allow {para}."),
    "report": ("Report to your {rel} that {core}.", "Inform your {rel} that {para}."),
}


def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.casefold()) if w not in STOP and len(w) > 2}


def build(rows):
    families = []
    for index, row in enumerate(rows, start=1):
        topic, intent, fam, res, frame, core, para, a, b, c = row
        familiar_s, familiar_p = FRAMES[frame]
        family = {
            "family_id": f"F{index:03d}",
            "template_group_id": f"TG_{index:03d}",
            "topic": topic,
            "intent": intent,
            "contexts": {
                "familiar": {
                    "relationship": fam,
                    "scenario": familiar_s.format(rel=fam, core=core, para=para),
                    "paraphrase": familiar_p.format(rel=fam, core=core, para=para),
                },
                "respectful": {
                    "relationship": res,
                    "scenario": familiar_s.format(rel=res, core=core, para=para),
                    "paraphrase": familiar_p.format(rel=res, core=core, para=para),
                },
            },
            "candidates": [
                {"id": "A", "register_label": "informal_hindi", "text": a},
                {"id": "B", "register_label": "respectful_hindi", "text": b},
                {"id": "C", "register_label": "genz_hinglish", "text": c},
            ],
            "preference_labels": None,
        }
        families.append(family)
    return families


def check(families):
    errors = []
    existing = [json.loads(line)["intent"] for line in (ROOT / "data/draft/families.jsonl").read_text().splitlines() if line.strip()]
    existing_words = [words(item) for item in existing]
    intents, scenes, paras, texts = [], [], [], []
    for family in families:
        fid = family["family_id"]
        intents.append(family["intent"].casefold())
        for audience, ctx in family["contexts"].items():
            scenes.append(ctx["scenario"].casefold())
            paras.append(ctx["paraphrase"].casefold())
            if ctx["scenario"].casefold() == ctx["paraphrase"].casefold():
                errors.append(f"{fid}/{audience}: scenario copies paraphrase")
            for label in ("scenario", "paraphrase"):
                if DEVANAGARI.search(ctx[label]):
                    errors.append(f"{fid}/{audience}: Devanagari in {label}")
        candidate_texts = []
        for candidate in family["candidates"]:
            text = candidate["text"].strip()
            candidate_texts.append(text.casefold())
            texts.append(text.casefold())
            if DEVANAGARI.search(text):
                errors.append(f"{fid}/{candidate['id']}: Devanagari")
            if not text:
                errors.append(f"{fid}/{candidate['id']}: empty")
        if len(set(candidate_texts)) < 3:
            errors.append(f"{fid}: candidate texts are not distinct")
        if candidate_texts[0].split()[0:1] == ["aap"] or candidate_texts[0].startswith("aap "):
            errors.append(f"{fid}: informal candidate addresses with aap")
        overlap = words(family["intent"])
        for old, old_words in zip(existing, existing_words):
            if not overlap or not old_words:
                continue
            score = len(overlap & old_words) / len(overlap | old_words)
            if score >= 0.6:
                errors.append(f"{fid}: intent overlaps existing '{old}' ({score:.2f})")
    for label, values in (("intent", intents), ("scenario", scenes), ("paraphrase", paras), ("candidate", texts)):
        if len(values) != len(set(values)):
            seen = {}
            for value in values:
                seen[value] = seen.get(value, 0) + 1
            for value, count in seen.items():
                if count > 1:
                    errors.append(f"duplicate {label} x{count}: {value[:120]}")
    if len(families) != 300:
        errors.append(f"expected 300 families, found {len(families)}")
    return errors


def main():
    rows = ROWS_A + ROWS_B + ROWS_C
    families = build(rows)
    errors = check(families)
    if errors:
        print(f"FAILED ({len(errors)})")
        for error in errors:
            print(" -", error)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "families.json").write_text(json.dumps(families, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT / "families.jsonl").write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in families), encoding="utf-8")
    print(f"Wrote {len(families)} families to {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
