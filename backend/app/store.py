from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Dict, List

import numpy as np

from .model import EmbeddingModel


@dataclass
class ConfusableCondition:
    name: str
    aliases: List[str] = field(default_factory=list)
    description: str
    seriousness_comparison: str
    overlapping_symptoms: List[str]
    resources: List[str]

    @property
    def text_for_embedding(self) -> str:
        symptoms = ", ".join(self.overlapping_symptoms)
        alias_text = ", ".join(self.aliases)
        return f"{self.name}. Also known as: {alias_text}. {self.description}. Symptoms: {symptoms}."


class ConditionStore:
    """In-memory miniature knowledge base.

    This is for demonstration and can be swapped with a real clinical KB.
    """

    def __init__(self) -> None:
        self._items: Dict[str, ConfusableCondition] = {}
        data_path = os.getenv("CONDITIONS_PATH", os.path.join(os.path.dirname(__file__), "..", "data", "conditions.json"))
        if os.path.isfile(os.path.abspath(data_path)):
            try:
                self._init_from_json(os.path.abspath(data_path))
            except Exception:
                # Fallback to seeds on any error
                self._init_seed_data()
        else:
            self._init_seed_data()

    @property
    def names(self) -> List[str]:
        return list(self._items.keys())

    @property
    def count(self) -> int:
        return len(self._items)

    def get(self, name: str) -> ConfusableCondition:
        return self._items[name]

    def vectors(self, model: EmbeddingModel) -> np.ndarray:
        texts = [c.text_for_embedding for c in self._items.values()]
        return model.encode(texts)

    def _add(self, c: ConfusableCondition) -> None:
        self._items[c.name] = c

    def _init_from_json(self, path: str) -> None:
        with open(path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        for row in payload:
            self._add(
                ConfusableCondition(
                    name=row["name"],
                    aliases=row.get("aliases", []),
                    description=row.get("description", ""),
                    seriousness_comparison=row.get("seriousness_comparison", ""),
                    overlapping_symptoms=row.get("overlapping_symptoms", []),
                    resources=row.get("resources", []),
                )
            )

    def _init_seed_data(self) -> None:
        # Diabetes pair
        self._add(
            ConfusableCondition(
                name="Diabetes Type 1",
                aliases=["Type 1 diabetes", "T1D"],
                description=(
                    "Autoimmune condition where the pancreas produces little to no insulin."
                ),
                seriousness_comparison="Similar severity but different management needs",
                overlapping_symptoms=[
                    "frequent urination",
                    "increased thirst",
                    "unexplained weight loss",
                    "fatigue",
                ],
                resources=[
                    "https://www.cdc.gov/diabetes/basics/what-is-type-1-diabetes.html",
                    "https://www.niddk.nih.gov/health-information/diabetes/overview/what-is-diabetes",
                ],
            )
        )

        self._add(
            ConfusableCondition(
                name="Diabetes Type 2",
                aliases=["Type 2 diabetes", "T2D"],
                description=(
                    "Metabolic disorder characterized by insulin resistance and relative insulin deficiency."
                ),
                seriousness_comparison="Chronic and potentially serious; risks increase without treatment",
                overlapping_symptoms=[
                    "frequent urination",
                    "increased thirst",
                    "blurred vision",
                    "slow-healing sores",
                ],
                resources=[
                    "https://www.cdc.gov/diabetes/basics/what-is-type-2-diabetes.html",
                    "https://www.who.int/news-room/fact-sheets/detail/diabetes",
                ],
            )
        )

        # Thyroid pair
        self._add(
            ConfusableCondition(
                name="Hypothyroidism",
                aliases=["Underactive thyroid"],
                description=(
                    "Underactive thyroid leading to low thyroid hormone levels."
                ),
                seriousness_comparison="Generally less acute but can be significant if untreated",
                overlapping_symptoms=[
                    "fatigue",
                    "weight gain",
                    "cold intolerance",
                    "depression",
                ],
                resources=[
                    "https://www.niddk.nih.gov/health-information/endocrine-diseases/hypothyroidism",
                    "https://www.thyroid.org/hypothyroidism/",
                ],
            )
        )

        self._add(
            ConfusableCondition(
                name="Hyperthyroidism",
                aliases=["Overactive thyroid"],
                description=(
                    "Overactive thyroid producing excess thyroid hormones."
                ),
                seriousness_comparison="Potentially more acute; risks include arrhythmia and bone loss",
                overlapping_symptoms=[
                    "weight loss",
                    "heat intolerance",
                    "anxiety",
                    "palpitations",
                ],
                resources=[
                    "https://www.niddk.nih.gov/health-information/endocrine-diseases/hyperthyroidism",
                    "https://www.thyroid.org/hyperthyroidism/",
                ],
            )
        )

        # Respiratory confusion
        self._add(
            ConfusableCondition(
                name="Asthma",
                aliases=["Bronchial asthma"],
                description="Chronic inflammatory airway disease causing reversible airflow obstruction.",
                seriousness_comparison="Variable severity; can be life-threatening in acute attacks",
                overlapping_symptoms=["wheezing", "shortness of breath", "chest tightness"],
                resources=[
                    "https://www.who.int/news-room/fact-sheets/detail/asthma",
                    "https://www.cdc.gov/asthma/default.htm",
                ],
            )
        )

        self._add(
            ConfusableCondition(
                name="COPD",
                aliases=["Chronic obstructive pulmonary disease"],
                description="Progressive airflow limitation usually due to emphysema and chronic bronchitis.",
                seriousness_comparison="Often more serious and progressive than asthma",
                overlapping_symptoms=[
                    "chronic cough",
                    "shortness of breath",
                    "sputum production",
                ],
                resources=[
                    "https://www.who.int/news-room/fact-sheets/detail/chronic-obstructive-pulmonary-disease-(copd)",
                    "https://www.nhlbi.nih.gov/health/copd",
                ],
            )
        )


