"""WisRule: rule mining with positive and negative rules.

The algorithm from iesa_wisdom_mining.py, kept as designed:

1. Each year becomes a "transaction": for every chosen column, did the value
   go up, down or stay the same against the year before?
2. Item sets that appear in at least `min_support` of the years are found
   level by level (Apriori).
3. Every frequent item set is split into "if A then C" rules, in a positive
   form (A goes with C) and a negative form (A goes with not-C).
4. Each rule is scored with confidence, utility, lift, UPII and WisVal, where
   WisVal = 0.4 x confidence + 0.3 x lift + 0.3 x UPII.

One thing differs from the original script: it counted an item set once for
every pair of smaller sets that could build it, so supports came out two to
six times too high (sometimes above 100%). Here each item set is counted once
per year it appears in.
"""

from __future__ import annotations

from itertools import combinations

import pandas as pd

UP, DOWN, SAME, FIRST = "up", "down", "unchanged", "first year"


def transactions(df: pd.DataFrame, columns: list[str]) -> list[list[str]]:
    """One list of items per row: '<column> up', '<column> down', ..."""
    rows: list[list[str]] = []
    previous = None
    for _, row in df.iterrows():
        items = []
        for col in columns:
            now = row[col]
            if pd.isna(now):
                continue
            before = None if previous is None else previous[col]
            if before is None or pd.isna(before):
                state = FIRST
            elif now > before:
                state = UP
            elif now < before:
                state = DOWN
            else:
                state = SAME
            items.append(f"{col} {state}")
        rows.append(items)
        previous = row
    return rows


def frequent_itemsets(rows: list[list[str]], min_support: float) -> dict[frozenset, float]:
    """Every item set whose support is at least `min_support`, with its support."""
    n = len(rows) or 1
    sets = [frozenset(r) for r in rows]
    support: dict[frozenset, float] = {}
    current = []
    for item in sorted({i for r in sets for i in r}):
        s = sum(item in r for r in sets) / n
        if s >= min_support:
            support[frozenset([item])] = s
            current.append(frozenset([item]))
    size = 2
    while current:
        candidates = {a | b for a in current for b in current if len(a | b) == size}
        current = []
        for candidate in candidates:
            s = sum(candidate <= r for r in sets) / n
            if s >= min_support:
                support[candidate] = s
                current.append(candidate)
        size += 1
    return support


def rules(rows: list[list[str]], min_support: float, min_confidence: float, min_utility: float) -> pd.DataFrame:
    """Mine and score the rules. Returns one row per rule, best WisVal first."""
    n = len(rows) or 1
    sets = [frozenset(r) for r in rows]
    support = frequent_itemsets(rows, min_support)
    found = []
    for itemset, joint_support in support.items():
        if len(itemset) < 2:
            continue
        for size in range(1, len(itemset)):
            for subset in combinations(sorted(itemset), size):
                a = frozenset(subset)
                c = itemset - a
                s_a, s_c = support.get(a, 0.0), support.get(c, 0.0)
                for positive in (True, False):
                    if positive:
                        other = s_c
                        confidence = s_a
                        utility = confidence / s_c if s_c else 0.0
                        joint = joint_support
                    else:
                        other = 1 - s_c
                        confidence = s_a * other
                        utility = confidence / other if other else 0.0
                        joint = sum(a <= r and not c <= r for r in sets) / n
                    expected = s_a * other
                    lift = joint / expected if expected else 0.0
                    upii = (joint - expected) / max(joint, expected) if max(joint, expected) else 0.0
                    if confidence >= min_confidence and utility >= min_utility:
                        found.append(
                            {
                                "If": ", ".join(sorted(a)),
                                "Then": ("not (" + ", ".join(sorted(c)) + ")") if not positive else ", ".join(sorted(c)),
                                "Rule type": "Positive" if positive else "Negative",
                                "Confidence": confidence,
                                "Utility": utility,
                                "Lift": lift,
                                "UPII": upii,
                                "WisVal": 0.4 * confidence + 0.3 * lift + 0.3 * upii,
                            }
                        )
    out = pd.DataFrame(found, columns=["If", "Then", "Rule type", "Confidence", "Utility", "Lift", "UPII", "WisVal"])
    return out.sort_values("WisVal", ascending=False).reset_index(drop=True)
