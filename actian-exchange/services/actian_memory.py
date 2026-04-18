"""Actian VectorAI-backed memory and retrieval for ActianExchange."""

from __future__ import annotations

import hashlib
import os
import sys
import threading
import uuid
from pathlib import Path
from typing import Any

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover
    def load_dotenv(*_args: Any, **_kwargs: Any) -> bool:
        return False


ROOT_ENV_PATH = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(ROOT_ENV_PATH)

try:  # pragma: no cover - import guarded for optional local envs
    from actian_vectorai import Distance, PointStruct, VectorAIClient, VectorParams
except ImportError:  # pragma: no cover
    vendor_path = ROOT_ENV_PATH.parent / "vendor"
    if vendor_path.exists() and str(vendor_path) not in sys.path:
        sys.path.insert(0, str(vendor_path))
    try:
        from actian_vectorai import Distance, PointStruct, VectorAIClient, VectorParams
    except ImportError:
        Distance = None
        PointStruct = None
        VectorAIClient = None
        VectorParams = None

try:  # pragma: no cover - import guarded for optional local envs
    from sentence_transformers import SentenceTransformer
except ImportError:  # pragma: no cover
    SentenceTransformer = None


def _clean_text(value: Any) -> str:
    return " ".join(str(value or "").strip().split())


def _hash_embed_text(text: str, dimensions: int) -> list[float]:
    cleaned = _clean_text(text) or "actianexchange"
    seed = cleaned.encode("utf-8")
    vector: list[float] = []
    counter = 0
    while len(vector) < dimensions:
        digest = hashlib.sha256(seed + counter.to_bytes(4, "big")).digest()
        for index in range(0, len(digest), 4):
            chunk = digest[index:index + 4]
            if len(chunk) < 4:
                continue
            value = int.from_bytes(chunk, "big", signed=False)
            vector.append((value / 4294967295.0) * 2.0 - 1.0)
            if len(vector) >= dimensions:
                break
        counter += 1

    norm = sum(component * component for component in vector) ** 0.5 or 1.0
    return [component / norm for component in vector]


def _stable_uuid(*parts: Any) -> str:
    seed = "::".join(_clean_text(part) for part in parts if _clean_text(part))
    if not seed:
        seed = "actianexchange"
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, seed))


class ActianMemoryService:
    """Index and retrieve grounded research context from Actian VectorAI DB."""

    def __init__(self) -> None:
        self.collection = os.getenv("ACTIAN_COLLECTION_NAME", "actianexchange_memory")
        self.host = os.getenv("VECTORAI_HOST", "localhost")
        self.port = int(os.getenv("VECTORAI_PORT", "50051"))
        self.dimensions = int(os.getenv("ACTIAN_VECTOR_DIMENSIONS", "384"))
        self.top_k = int(os.getenv("ACTIAN_TOP_K", "4"))
        self.seeded = False
        self.initialized = False
        self.disabled_reason: str | None = None
        self._model: Any | None = None
        self._lock = threading.Lock()

    @property
    def available(self) -> bool:
        return VectorAIClient is not None and PointStruct is not None and VectorParams is not None

    def _client(self) -> Any:
        if VectorAIClient is None:  # pragma: no cover
            raise RuntimeError("actian-vectorai package is not installed")
        return VectorAIClient(f"{self.host}:{self.port}")

    def _model_instance(self) -> Any:
        if SentenceTransformer is None:  # pragma: no cover
            return None
        if self._model is None:
            self._model = SentenceTransformer(os.getenv("ACTIAN_EMBED_MODEL", "all-MiniLM-L6-v2"))
        return self._model

    def initialize(self) -> bool:
        """Create the Actian collection and seed a small offline corpus."""
        if not self.available:
            self.disabled_reason = "Actian VectorAI dependencies are unavailable"
            return False
        if self.initialized:
            return True
        with self._lock:
            if self.initialized:
                return True
            try:
                with self._client() as client:
                    if not client.collections.exists(self.collection):
                        client.collections.create(
                            self.collection,
                            vectors_config=VectorParams(size=self.dimensions, distance=Distance.Cosine),
                        )
                self.initialized = True
                self.seed_static_memory()
                return True
            except Exception as exc:  # pragma: no cover
                self.disabled_reason = str(exc)
                return False

    def seed_static_memory(self) -> None:
        """Seed a compact local corpus so Actian retrieval works offline immediately."""
        if self.seeded or not self.initialize():
            return
        documents = [
            {
                "id": _stable_uuid("guide", "frontdesk"),
                "text": "ActianExchange frontdesk combines specialist market, funding, liquidation, sentiment, narrative, and orderbook agents into one explainable desk verdict. The desk should explain why a market is bullish, bearish, or neutral, then show what to monitor next.",
                "metadata": {"doc_name": "Frontdesk Guide", "source": "actian-system-memory", "agent": "frontdesk", "type": "playbook"},
            },
            {
                "id": _stable_uuid("guide", "market"),
                "text": "Market agent focuses on structure, price change, open interest, and volume. Strong positive price action with expanding open interest supports a bullish structure. Weak price action with fading participation supports a bearish structure.",
                "metadata": {"doc_name": "Market Agent Guide", "source": "actian-system-memory", "agent": "market", "type": "playbook"},
            },
            {
                "id": _stable_uuid("guide", "funding"),
                "text": "Funding agent studies carry and crowding. Negative funding with resilient price can support a squeeze-driven bullish thesis. Positive funding with stretched price can signal crowded long risk.",
                "metadata": {"doc_name": "Funding Agent Guide", "source": "actian-system-memory", "agent": "funding", "type": "playbook"},
            },
            {
                "id": _stable_uuid("guide", "liquidation"),
                "text": "Liquidation agent tracks forced flow. When short liquidations dominate, upside continuation gets support. When long liquidations dominate, downside continuation gets support. Balanced liquidations mean weaker forced-flow edge.",
                "metadata": {"doc_name": "Liquidation Agent Guide", "source": "actian-system-memory", "agent": "liquidation", "type": "playbook"},
            },
            {
                "id": _stable_uuid("guide", "sentiment"),
                "text": "Sentiment agent watches attention, ranking, and discussion intensity. Strong attention confirms momentum only if the broader desk also agrees. Thin attention should reduce conviction rather than create it.",
                "metadata": {"doc_name": "Sentiment Agent Guide", "source": "actian-system-memory", "agent": "sentiment", "type": "playbook"},
            },
            {
                "id": _stable_uuid("guide", "narrative"),
                "text": "Narrative agent explains the active story around the market. Strong catalyst alignment helps a trend extend. Mixed or thin narrative coverage should be treated as confirmation only, not the lead signal.",
                "metadata": {"doc_name": "Narrative Agent Guide", "source": "actian-system-memory", "agent": "narrative", "type": "playbook"},
            },
            {
                "id": _stable_uuid("guide", "orderbook"),
                "text": "Orderbook agent studies imbalance, depth, and wall pressure. Bid-heavy depth supports continuation, while strong ask walls can cap upside. Balanced books reduce conviction and call for patience.",
                "metadata": {"doc_name": "Orderbook Agent Guide", "source": "actian-system-memory", "agent": "orderbook", "type": "playbook"},
            },
            {
                "id": _stable_uuid("guide", "offline"),
                "text": "ActianExchange is designed to stay useful offline. Actian VectorAI stores playbooks, prior desk summaries, and agent notes locally so research retrieval still works even when live upstream feeds stall.",
                "metadata": {"doc_name": "Offline Operations Guide", "source": "actian-system-memory", "agent": "frontdesk", "type": "ops"},
            },
        ]
        self.upsert_documents(documents)
        self.seeded = True

    def _embed_texts(self, texts: list[str]) -> list[list[float]]:
        model = self._model_instance()
        if model is None:
            return [_hash_embed_text(text, self.dimensions) for text in texts]
        vectors = model.encode(texts, show_progress_bar=False)
        return [vector.tolist() if hasattr(vector, "tolist") else list(vector) for vector in vectors]

    def upsert_documents(self, documents: list[dict[str, Any]]) -> None:
        """Embed and upsert memory documents into Actian."""
        if not documents or not self.initialize():
            return
        texts = [_clean_text(document.get("text")) for document in documents]
        if not any(texts):
            return
        try:
            vectors = self._embed_texts(texts)
            points = []
            for document, vector, text in zip(documents, vectors, texts, strict=False):
                points.append(
                    PointStruct(
                        id=document["id"],
                        vector=vector,
                        payload={
                            "text": text,
                            "metadata": document.get("metadata", {}),
                        },
                    )
                )
            with self._client() as client:
                client.points.upsert(self.collection, points)
        except Exception as exc:  # pragma: no cover
            self.disabled_reason = str(exc)

    def index_signal_snapshot(self, symbol: str, reports: dict[str, Any], signal_payload: dict[str, Any]) -> None:
        """Store the latest desk snapshot so every agent can retrieve from Actian memory."""
        if not isinstance(reports, dict):
            return
        final_signal = _clean_text(signal_payload.get("final_signal", "HOLD"))
        confidence = float(signal_payload.get("confidence_pct", 0.0) or 0.0)
        documents: list[dict[str, Any]] = []
        for agent_key, workspace in reports.items():
            if not isinstance(workspace, dict):
                continue
            report_text = _clean_text(workspace.get("report"))
            overall_context = _clean_text(workspace.get("overall_context"))
            text = f"{symbol} {agent_key} verdict {workspace.get('verdict')} | {report_text} | {overall_context} | desk {final_signal} {confidence:.0f}% confidence"
            doc_id = _stable_uuid(symbol, agent_key, text)
            documents.append(
                {
                    "id": doc_id,
                    "text": text,
                    "metadata": {
                        "doc_name": f"{symbol} {workspace.get('agent_label', agent_key)} Snapshot",
                        "source": "actianexchange-live-memory",
                        "symbol": symbol,
                        "agent": agent_key,
                        "type": "live_snapshot",
                        "final_signal": final_signal,
                    },
                }
            )
        self.upsert_documents(documents)

    def _scroll_keyword(self, query: str, top_k: int) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        needle = query.casefold()
        try:
            with self._client() as client:
                offset = None
                while True:
                    points, next_offset = client.points.scroll(
                        self.collection,
                        offset=offset,
                        limit=96,
                        with_payload=True,
                    )
                    if not points:
                        break
                    for point in points:
                        payload = point.payload or {}
                        text = _clean_text(payload.get("text"))
                        if needle in text.casefold():
                            results.append(
                                {
                                    "id": str(point.id),
                                    "text": text,
                                    "metadata": payload.get("metadata", {}),
                                    "score": 0.0,
                                }
                            )
                            if len(results) >= top_k:
                                return results
                    if next_offset is None:
                        break
                    offset = next_offset
        except Exception as exc:  # pragma: no cover
            self.disabled_reason = str(exc)
        return results

    def _vector_lookup(self, query: str, top_k: int) -> list[dict[str, Any]]:
        try:
            vector = self._embed_texts([query])[0]
            with self._client() as client:
                results = client.points.search(
                    self.collection,
                    vector=vector,
                    limit=top_k,
                    with_payload=True,
                )
            return [
                {
                    "id": str(result.id),
                    "text": _clean_text((result.payload or {}).get("text")),
                    "metadata": (result.payload or {}).get("metadata", {}),
                    "score": float(getattr(result, "score", 0.0) or 0.0),
                }
                for result in results
            ]
        except Exception as exc:  # pragma: no cover
            self.disabled_reason = str(exc)
            return []

    def hybrid_search(self, query: str, top_k: int | None = None) -> list[dict[str, Any]]:
        """Run lightweight Actian vector + keyword retrieval with reciprocal rank fusion."""
        if not self.initialize():
            return []
        limit = top_k or self.top_k
        vec_results = self._vector_lookup(query, limit * 2)
        kw_results = self._scroll_keyword(query, limit * 2)
        scores: dict[str, float] = {}
        docs: dict[str, dict[str, Any]] = {}
        for bucket in (vec_results, kw_results):
            for rank, item in enumerate(bucket):
                item_id = str(item.get("id"))
                scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (60 + rank + 1)
                docs[item_id] = item
        ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
        results: list[dict[str, Any]] = []
        for item_id, score in ranked[:limit]:
            item = dict(docs[item_id])
            item["rrf_score"] = round(score, 4)
            results.append(item)
        return results

    def list_documents(self, limit: int = 512) -> list[dict[str, Any]]:
        """Return stored Actian documents so higher layers can build deterministic local views."""
        if not self.initialize():
            return []
        results: list[dict[str, Any]] = []
        try:
            with self._client() as client:
                offset = None
                while len(results) < limit:
                    points, next_offset = client.points.scroll(
                        self.collection,
                        offset=offset,
                        limit=min(128, limit - len(results)),
                        with_payload=True,
                    )
                    if not points:
                        break
                    for point in points:
                        payload = point.payload or {}
                        results.append(
                            {
                                "id": str(point.id),
                                "text": _clean_text(payload.get("text")),
                                "metadata": payload.get("metadata", {}),
                            }
                        )
                        if len(results) >= limit:
                            break
                    if next_offset is None:
                        break
                    offset = next_offset
        except Exception as exc:  # pragma: no cover
            self.disabled_reason = str(exc)
        return results

    def retrieve_for_agent(
        self,
        symbol: str,
        agent_key: str,
        report_text: str,
        overall_context: str = "",
        top_k: int | None = None,
    ) -> list[dict[str, Any]]:
        """Return the best Actian memory chunks for one agent workspace."""
        query = _clean_text(f"{symbol} {agent_key} {report_text} {overall_context}")
        if not query:
            return []
        limit = top_k or self.top_k
        exact_matches: list[dict[str, Any]] = []
        same_agent_matches: list[dict[str, Any]] = []
        same_symbol_matches: list[dict[str, Any]] = []

        for item in self.list_documents(limit=512):
            metadata = item.get("metadata", {}) if isinstance(item.get("metadata"), dict) else {}
            text = _clean_text(item.get("text"))
            if not text:
                continue

            normalized = {
                "title": metadata.get("doc_name") or f"{agent_key.title()} memory",
                "source": metadata.get("source") or "actianexchange-memory",
                "text": text,
                "score": 1.0,
            }

            same_symbol = metadata.get("symbol") == symbol
            same_agent = metadata.get("agent") == agent_key
            if same_symbol and same_agent:
                exact_matches.append(normalized)
            elif same_agent:
                same_agent_matches.append(normalized)
            elif same_symbol and metadata.get("agent") in {agent_key, "frontdesk"}:
                same_symbol_matches.append(normalized)

        results = exact_matches + same_agent_matches + same_symbol_matches
        hybrid_results = self.hybrid_search(query, top_k=limit * 2)
        normalized: list[dict[str, Any]] = []
        seen: set[tuple[str, str]] = set()

        for result in results:
            key = (str(result.get("title", "")), str(result.get("text", "")))
            if key in seen:
                continue
            seen.add(key)
            normalized.append(result)
            if len(normalized) >= limit:
                return normalized

        for result in hybrid_results:
            metadata = result.get("metadata", {}) if isinstance(result.get("metadata"), dict) else {}
            text = _clean_text(result.get("text"))
            if not text:
                continue
            item = {
                "title": metadata.get("doc_name") or f"{agent_key.title()} memory",
                "source": metadata.get("source") or "actianexchange-memory",
                "text": text,
                "score": result.get("rrf_score", result.get("score", 0.0)),
            }
            key = (str(item["title"]), str(item["text"]))
            if key in seen:
                continue
            seen.add(key)
            normalized.append(item)
            if len(normalized) >= limit:
                break
        return normalized
