"""Deterministic V2 tasks and separate answer key. No model calls."""
import json
from pathlib import Path

from ldice.game import validate
from ldice.oracle import exact

DEST = Path(__file__).resolve().parents[1] / "data/v2"
# (observer dice, number hidden, target face, minimum total)
# First eight positions shared across policies, last eight specific to each tier.
COMMON = [
    ([4, 4], 3, 4, 2), ([2, 5], 3, 1, 1), ([3, 6], 4, 3, 2),
    ([1, 5], 3, 5, 3), ([6, 6], 4, 6, 4), ([4, 2], 3, 2, 4),
    ([1, 2], 4, 4, 3), ([1, 6], 4, 3, 5),
]
EXTRA = {
    "easy": [
        ([3, 5], 2, 5, 1), ([1, 1], 2, 1, 3), ([4, 6], 2, 2, 2),
        ([2, 3], 2, 6, 3), ([2, 4], 4, 2, 1), ([5, 5], 4, 5, 6),
        ([6, 1], 3, 3, 1), ([3, 3], 4, 3, 3),
    ],
    "medium": [
        ([2, 6], 5, 6, 1), ([4, 1], 5, 2, 1), ([5, 6], 5, 5, 3),
        ([1, 1], 5, 1, 5), ([2, 5], 5, 4, 4), ([1, 4], 5, 3, 5),
        ([6, 6], 3, 6, 3), ([2, 4], 4, 5, 1),
    ],
    "hard": [
        ([1, 3], 5, 3, 2), ([2, 5], 5, 1, 2), ([4, 4], 5, 4, 5),
        ([5, 6], 6, 6, 2), ([3, 3], 6, 3, 4), ([6, 2], 6, 1, 3),
        ([2, 4], 6, 2, 5), ([1, 5], 6, 5, 7),
    ],
}
POLICIES = {"easy": "nonadversarial", "medium": "adversarial", "hard": "private_hand"}


def generate():
    for level, policy in POLICIES.items():
        for i, (own, n, face, quantity) in enumerate(COMMON + EXTRA[level], 1):
            key = f"V2_{level}_{i:02}"
            case = dict(id=key, position_id=f"shared_{i:02}" if i <= len(COMMON) else key,
                        difficulty=level, own_dice=own, hidden_dice=n, face=face,
                        quantity=quantity, condition=policy, bid_observed=True)
            validate(case)
            yield case


def answer(case):
    result = exact(case)
    return dict(id=case["id"], **result,
                optimal_action="accept" if result["posterior"] >= .5 else "challenge")


def overview(cases):
    lines = ["# V2 cases and reference answers", "",
             "Cases 01–08 share positions across policies. Cases 09–16 are specific to each group. "
             "Actions use unrounded posteriors. The claim specifies a minimum count across both hands.", "",
             "| Case | Observer dice | Hidden dice | Minimum count | Prior | Posterior | Optimal action |",
             "|---|---|---:|---|---:|---:|---|"]
    for c in sorted(cases, key=lambda c: c["id"][-2:]):
        a = answer(c)
        action = a["optimal_action"].capitalize()
        lines.append(f"| {c['id']} | {c['own_dice']} | {c['hidden_dice']} | "
                     f"{c['quantity']} of face {c['face']} | {a['prior']:.4%} | "
                     f"{a['posterior']:.4%} | {action} |")
    return "\n".join(lines) + "\n"


def main():
    cases = list(generate())
    DEST.mkdir(exist_ok=True)
    for name, rows in [("cases", cases), ("answers", map(answer, cases))]:
        (DEST / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (DEST / "overview.md").write_text(overview(cases))
    print(f"Built {len(cases)} V2 cases and answers in {DEST}")


if __name__ == "__main__":
    main()
