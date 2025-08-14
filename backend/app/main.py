from __future__ import annotations

import os
from typing import List, Dict, Any

import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .model import EmbeddingModel
from .store import ConditionStore, ConfusableCondition
from .chat import extract_name, is_greeting, find_best_conditions


class ConfusionRequest(BaseModel):
    disease: str
    top_k: int = 5
    user_name: str | None = None


class ConfusableResponse(BaseModel):
    name: str
    probability: float
    description: str
    seriousness_comparison: str
    overlapping_symptoms: List[str]
    resources: List[str]


class ConfusionResponse(BaseModel):
    query: str
    greeting: str | None = None
    results: List[ConfusableResponse]


def create_app() -> FastAPI:
    app = FastAPI(title="CoDoc Backend", version="0.1.0")

    # Lazy singletons
    embedding_backend = os.getenv("EMBEDDING_BACKEND", "biobert").lower()
    model = EmbeddingModel(backend=embedding_backend)
    store = ConditionStore()

    # Pre-fit TF-IDF and warm up embeddings by encoding store texts once
    _ = store.vectors(model)

    # CORS for local dev and Flutter web/mobile debugging
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health")
    def health() -> Dict[str, Any]:
        return {"status": "ok", "model": model.name, "count": store.count}

    @app.post("/confusions", response_model=ConfusionResponse)
    def confusions(req: ConfusionRequest) -> ConfusionResponse:
        query = req.disease.strip()
        if not query:
            raise HTTPException(status_code=400, detail="disease is required")

        names, vectors = store.names, store.vectors(model)
        query_vec = model.encode([query])[0]
        if vectors.size == 0:
            return ConfusionResponse(query=query, results=[])

        # cosine similarities
        denom = np.linalg.norm(vectors, axis=1) * np.linalg.norm(query_vec)
        sim = (vectors @ query_vec) / np.clip(denom, 1e-9, None)

        # convert to pseudo-probabilities by softmax
        # temperature to soften; avoid overconfidence
        temperature = 0.5
        logits = sim / max(temperature, 1e-6)
        exps = np.exp(logits - np.max(logits))
        probs = exps / np.sum(exps)

        # top-k excluding exact match if present
        k = min(req.top_k, len(names))
        top_idx = np.argsort(-probs)[:k + 1]

        results: List[ConfusableResponse] = []
        for idx in top_idx:
            name = names[idx]
            if name.lower() == query.lower():
                continue
            c: ConfusableCondition = store.get(name)
            results.append(
                ConfusableResponse(
                    name=c.name,
                    probability=float(probs[idx]),
                    description=c.description,
                    seriousness_comparison=c.seriousness_comparison,
                    overlapping_symptoms=c.overlapping_symptoms,
                    resources=c.resources,
                )
            )
            if len(results) >= k:
                break

        greeting = None
        if req.user_name:
            greeting = f"Hey {req.user_name}, here are conditions commonly confused with '{query}'. This is educational only — consult your clinician for care."

        return ConfusionResponse(query=query, greeting=greeting, results=results)

    @app.post("/chat")
    def chat(message: ConfusionRequest) -> ConfusionResponse:
        text = message.disease.strip()
        if not text:
            raise HTTPException(status_code=400, detail="message is required")

        # Name extraction and greeting
        name = extract_name(text) or message.user_name
        greeting: str | None = None
        if name and is_greeting(text):
            greeting = f"Hey {name}, how can I help you today? You can tell me your diagnosed disease or symptoms."
        elif is_greeting(text):
            greeting = "Hey there, how can I help you today? Tell me your diagnosed disease or symptoms."

        # Try to map the message to a condition
        best = find_best_conditions(text, store, model)
        if best and len(best) == 1 and best[0][1] >= 1.0 - 1e-6:
            # Exact-ish disease mentioned; return confusions for it
            return confusions(ConfusionRequest(disease=best[0][0].name, top_k=message.top_k, user_name=name))

        results: List[ConfusableResponse] = []
        for cond, score in best:
            results.append(
                ConfusableResponse(
                    name=cond.name,
                    probability=float(score),
                    description=cond.description,
                    seriousness_comparison=cond.seriousness_comparison,
                    overlapping_symptoms=cond.overlapping_symptoms,
                    resources=cond.resources,
                )
            )

        return ConfusionResponse(query=text, greeting=greeting, results=results)

    return app


app = create_app()


