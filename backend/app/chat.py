from __future__ import annotations

import re
from typing import List, Tuple

import numpy as np

from .model import EmbeddingModel
from .store import ConditionStore, ConfusableCondition


def extract_name(text: str) -> str | None:
    lowered = text.strip()
    patterns = [
        r"(?:my name is|i am|i'm|im|this is|call me)\s+([A-Za-z][A-Za-z\-']{1,40})",
    ]
    for p in patterns:
        m = re.search(p, lowered, flags=re.IGNORECASE)
        if m:
            name = m.group(1)
            # Normalize capitalization
            return name[0].upper() + name[1:]
    return None


def is_greeting(text: str) -> bool:
    t = text.lower().strip()
    greetings = ["hi", "hello", "hey", "yo", "good morning", "good evening", "good afternoon"]
    return any(g in t for g in greetings) and len(t.split()) <= 6


def find_best_conditions(message: str, store: ConditionStore, model: EmbeddingModel, k: int = 5) -> List[Tuple[ConfusableCondition, float]]:
    # First pass: alias/name exact-ish match
    msg = message.lower()
    for cond in store._items.values():
        terms = [cond.name.lower()] + [a.lower() for a in cond.aliases]
        if any(term in msg for term in terms):
            # If message already contains a specific disorder, treat that as query for confusions
            # Return empty list to signal downstream to compute confusions for the found name
            return [(cond, 1.0)]

    # Fallback: embedding similarity between message and each condition text
    msg_vec = model.encode([message])[0]
    vectors = store.vectors(model)

    denom = np.linalg.norm(vectors, axis=1) * np.linalg.norm(msg_vec)
    sim = (vectors @ msg_vec) / np.clip(denom, 1e-9, None)

    # If similarity is very low across the board, likely smalltalk
    if float(np.max(sim)) < 0.15:
        return []

    idxs = np.argsort(-sim)[:k]
    results: List[Tuple[ConfusableCondition, float]] = []
    names = store.names
    for i in idxs:
        results.append((store.get(names[i]), float(sim[i])))
    return results




