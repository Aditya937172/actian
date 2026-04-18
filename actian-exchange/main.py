"""ActianExchange FastAPI app using only local Actian VectorAI memory."""

from __future__ import annotations

import math
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from services.actian_memory import ActianMemoryService

ROOT_DIR = Path(__file__).resolve().parent.parent
UI_DIR = ROOT_DIR / "ui"

SYMBOL_ALIASES = {
    "BTC": "BTC-USDC",
    "ETH": "ETH-USDC",
    "SOL": "SOL-USDC",
    "JUP": "JUP-USDC",
    "BONK": "BONK-USDC",
    "ARB": "ARB-USDC",
}

AGENT_LABELS = {
    "frontdesk": "Frontdesk Agent",
    "market": "Market Agent",
    "funding": "Funding Agent",
    "liquidation": "Liquidation Agent",
    "sentiment": "Sentiment Agent",
    "narrative": "Narrative Agent",
    "orderbook": "Orderbook Agent",
}

MARKET_DATA: dict[str, dict[str, Any]] = {
    "BTC-USDC": {
        "ticker": "BTC",
        "price": 74734.0,
        "change_24h": 2.31,
        "open_interest": 234_000_000.0,
        "volume_24h": 1_240_000_000.0,
        "funding_apy": -16.4,
        "macro_alert": "Macro alert: Risk-on across BTC, ETH, SOL",
        "themes": ["Institutional flows", "Short squeeze", "Bid support"],
        "headlines": [
            "ETF desks keep adding BTC on intraday retracements.",
            "Macro desk sees spot-led demand absorbing nearby supply.",
            "Short positioning remains vulnerable above the breakout shelf.",
        ],
        "agents": {
            "market": {"signal": "BULLISH", "evidence": "Price is above the stored trend band and turnover keeps expanding."},
            "funding": {"signal": "BULLISH", "evidence": "Negative carry shows shorts are still paying into a resilient tape."},
            "liquidation": {
                "signal": "BULLISH",
                "evidence": "Short liquidations are dominating forced flow.",
                "long_liquidations_usd": 380_000.0,
                "short_liquidations_usd": 2_180_000.0,
            },
            "sentiment": {
                "signal": "BULLISH",
                "evidence": "Smart-money attention is expanding with trend confirmation.",
                "sentiment_score": 71,
                "mention_count_24h": 184,
                "is_trending": True,
            },
            "narrative": {
                "signal": "BULLISH",
                "evidence": "Institutional accumulation and breakout continuation remain the dominant story.",
                "bullish_hits": 3,
                "bearish_hits": 1,
                "confidence": "HIGH",
            },
            "orderbook": {
                "signal": "NEUTRAL",
                "evidence": "Bid support is healthy, but a visible ask shelf keeps the move orderly rather than explosive.",
                "imbalance_ratio": 0.62,
                "wall_alert": "Ask wall sits near 75k and caps immediate continuation.",
            },
        },
    },
    "ETH-USDC": {
        "ticker": "ETH",
        "price": 2324.0,
        "change_24h": -0.18,
        "open_interest": 118_000_000.0,
        "volume_24h": 255_000_000.0,
        "funding_apy": -2.8,
        "macro_alert": "Macro alert: Rotation into majors while ETH pauses below resistance",
        "themes": ["Range compression", "Rotation watch", "Overhead supply"],
        "headlines": [
            "ETH is compressing while BTC leads the majors.",
            "Desk notes overhead inventory near the local resistance band.",
            "Carry is soft, but the move lacks a clean impulse.",
        ],
        "agents": {
            "market": {"signal": "NEUTRAL", "evidence": "Price is trapped inside a stored balance zone with no clean expansion yet."},
            "funding": {"signal": "BULLISH", "evidence": "Carry remains slightly negative, which still limits crowded-long risk."},
            "liquidation": {
                "signal": "NEUTRAL",
                "evidence": "Forced flow is balanced and does not yet define direction.",
                "long_liquidations_usd": 510_000.0,
                "short_liquidations_usd": 620_000.0,
            },
            "sentiment": {
                "signal": "NEUTRAL",
                "evidence": "Attention is present, but conviction is not accelerating.",
                "sentiment_score": 54,
                "mention_count_24h": 116,
                "is_trending": False,
            },
            "narrative": {
                "signal": "NEUTRAL",
                "evidence": "Rotation chatter is active, but the story is not one-sided enough to lead the desk.",
                "bullish_hits": 2,
                "bearish_hits": 2,
                "confidence": "MEDIUM",
            },
            "orderbook": {
                "signal": "BEARISH",
                "evidence": "Offer pressure stacks above the local range and keeps the ceiling heavy.",
                "imbalance_ratio": 0.41,
                "wall_alert": "Ask pressure clusters above 2.35k and keeps ETH capped.",
            },
        },
    },
    "SOL-USDC": {
        "ticker": "SOL",
        "price": 148.0,
        "change_24h": 1.42,
        "open_interest": 82_400_000.0,
        "volume_24h": 188_000_000.0,
        "funding_apy": -4.6,
        "macro_alert": "Macro alert: Momentum remains constructive across high-beta majors",
        "themes": ["Momentum continuation", "Funding reset", "Trend support"],
        "headlines": [
            "SOL remains above trend support with momentum still constructive.",
            "Funding reset improved the carry backdrop for continuation.",
            "Orderbook support continues to refill on pullbacks.",
        ],
        "agents": {
            "market": {"signal": "BULLISH", "evidence": "Price holds above the local trend shelf with clean follow-through."},
            "funding": {"signal": "BULLISH", "evidence": "Negative carry resets the trade and supports upside continuation."},
            "liquidation": {
                "signal": "BULLISH",
                "evidence": "Short-side forced flow is still the larger liquidation bucket.",
                "long_liquidations_usd": 260_000.0,
                "short_liquidations_usd": 1_080_000.0,
            },
            "sentiment": {
                "signal": "BULLISH",
                "evidence": "Momentum names keep attracting fresh attention.",
                "sentiment_score": 68,
                "mention_count_24h": 149,
                "is_trending": True,
            },
            "narrative": {
                "signal": "NEUTRAL",
                "evidence": "The story is supportive, but not strong enough to add extra conviction beyond the tape.",
                "bullish_hits": 2,
                "bearish_hits": 1,
                "confidence": "MEDIUM",
            },
            "orderbook": {
                "signal": "BULLISH",
                "evidence": "Bid support keeps refreshing and near-term resistance is thinner than recent sessions.",
                "imbalance_ratio": 0.66,
                "wall_alert": None,
            },
        },
    },
    "JUP-USDC": {
        "ticker": "JUP",
        "price": 1.19,
        "change_24h": 3.82,
        "open_interest": 28_500_000.0,
        "volume_24h": 92_000_000.0,
        "funding_apy": -7.9,
        "macro_alert": "Macro alert: High-beta rotation is favoring JUP and SOL",
        "themes": ["High-beta rotation", "Short squeeze", "Flow acceleration"],
        "headlines": [
            "JUP is benefiting from the current high-beta rotation regime.",
            "Negative funding is amplifying squeeze risk on strength.",
            "Momentum participation is improving across the local tape.",
        ],
        "agents": {
            "market": {"signal": "BULLISH", "evidence": "Price is extending above a stored breakout shelf with rising participation."},
            "funding": {"signal": "BULLISH", "evidence": "Carry is deeply negative and still supportive of upside pressure."},
            "liquidation": {
                "signal": "BULLISH",
                "evidence": "Recent squeeze pressure is still favoring the upside.",
                "long_liquidations_usd": 120_000.0,
                "short_liquidations_usd": 690_000.0,
            },
            "sentiment": {
                "signal": "BULLISH",
                "evidence": "Attention has moved back into the name with trend confirmation.",
                "sentiment_score": 74,
                "mention_count_24h": 128,
                "is_trending": True,
            },
            "narrative": {
                "signal": "BULLISH",
                "evidence": "Rotation and squeeze narratives are both aligned with the current move.",
                "bullish_hits": 3,
                "bearish_hits": 0,
                "confidence": "HIGH",
            },
            "orderbook": {
                "signal": "NEUTRAL",
                "evidence": "Liquidity is constructive but still prone to sudden air pockets.",
                "imbalance_ratio": 0.58,
                "wall_alert": None,
            },
        },
    },
    "BONK-USDC": {
        "ticker": "BONK",
        "price": 0.0000312,
        "change_24h": -2.64,
        "open_interest": 19_500_000.0,
        "volume_24h": 68_000_000.0,
        "funding_apy": 6.4,
        "macro_alert": "Macro alert: Memecoin beta is cooling while majors retain sponsorship",
        "themes": ["Crowded longs", "Offer pressure", "Momentum fade"],
        "headlines": [
            "BONK is struggling to hold recent momentum highs.",
            "Positive carry implies a more crowded long-side book.",
            "Offer pressure is outpacing fresh demand near the top of range.",
        ],
        "agents": {
            "market": {"signal": "BEARISH", "evidence": "Price is slipping below stored trend support with fading turnover."},
            "funding": {"signal": "BEARISH", "evidence": "Positive carry suggests the long side is crowded into a weakening tape."},
            "liquidation": {
                "signal": "BEARISH",
                "evidence": "Long-side forced flow is the larger bucket during the latest fade.",
                "long_liquidations_usd": 780_000.0,
                "short_liquidations_usd": 210_000.0,
            },
            "sentiment": {
                "signal": "BEARISH",
                "evidence": "Attention is fading after the last impulsive run.",
                "sentiment_score": 36,
                "mention_count_24h": 88,
                "is_trending": False,
            },
            "narrative": {
                "signal": "NEUTRAL",
                "evidence": "Narrative support exists, but it is no longer strong enough to overrule the weak tape.",
                "bullish_hits": 1,
                "bearish_hits": 2,
                "confidence": "LOW",
            },
            "orderbook": {
                "signal": "BEARISH",
                "evidence": "Ask pressure keeps rebuilding above price and support is thinner on each bounce.",
                "imbalance_ratio": 0.34,
                "wall_alert": "Supply keeps reloading above the last failed bounce.",
            },
        },
    },
    "ARB-USDC": {
        "ticker": "ARB",
        "price": 1.07,
        "change_24h": 0.24,
        "open_interest": 16_200_000.0,
        "volume_24h": 52_000_000.0,
        "funding_apy": 1.2,
        "macro_alert": "Macro alert: Alt L2s are mixed while majors lead",
        "themes": ["Balance", "Selective rotation", "Muted follow-through"],
        "headlines": [
            "ARB remains range-bound while the stronger majors lead.",
            "Carry is neutral-to-positive but not extreme.",
            "Desk sees no strong catalyst overpowering the balance zone.",
        ],
        "agents": {
            "market": {"signal": "NEUTRAL", "evidence": "Price is rotating inside a balance band without directional expansion."},
            "funding": {"signal": "NEUTRAL", "evidence": "Carry is modest and does not strongly tilt the setup either way."},
            "liquidation": {
                "signal": "NEUTRAL",
                "evidence": "Forced flow remains too small to define the next move.",
                "long_liquidations_usd": 120_000.0,
                "short_liquidations_usd": 140_000.0,
            },
            "sentiment": {
                "signal": "NEUTRAL",
                "evidence": "Attention is present but not impulsive.",
                "sentiment_score": 52,
                "mention_count_24h": 73,
                "is_trending": False,
            },
            "narrative": {
                "signal": "NEUTRAL",
                "evidence": "Narrative support is mixed and still secondary to structure.",
                "bullish_hits": 1,
                "bearish_hits": 1,
                "confidence": "MEDIUM",
            },
            "orderbook": {
                "signal": "NEUTRAL",
                "evidence": "The book is balanced with no dominant wall forcing a directional read.",
                "imbalance_ratio": 0.5,
                "wall_alert": None,
            },
        },
    },
}

app = FastAPI(title="ActianExchange")
memory = ActianMemoryService()
SEEDED = False


class AgentChatRequest(BaseModel):
    symbol: str
    agent: str
    question: str


def stable_doc_id(*parts: Any) -> str:
    seed = "::".join(" ".join(str(part or "").split()) for part in parts if str(part or "").strip())
    if not seed:
        seed = "actianexchange"
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, seed))


def utc_timestamp() -> str:
    return datetime.now(timezone.utc).isoformat()


def normalize_symbol(symbol: str) -> str:
    key = symbol.strip().upper()
    if key in MARKET_DATA:
        return key
    if key in SYMBOL_ALIASES:
        return SYMBOL_ALIASES[key]
    if key.endswith("-USDC") and key in MARKET_DATA:
        return key
    raise HTTPException(status_code=404, detail=f"Unknown market symbol: {symbol}")


def validate_agent_key(agent: str) -> str:
    key = agent.strip().lower()
    if key not in AGENT_LABELS:
        raise HTTPException(status_code=400, detail=f"Unknown agent: {agent}")
    return key


def signal_value(signal: str) -> int:
    normalized = str(signal).upper()
    if normalized == "BULLISH":
        return 1
    if normalized == "BEARISH":
        return -1
    return 0


def compute_final_signal(agent_map: dict[str, dict[str, Any]]) -> tuple[str, int, float]:
    score = sum(signal_value(agent.get("signal", "NEUTRAL")) for agent in agent_map.values())
    final_signal = "BUY" if score >= 2 else "SELL" if score <= -2 else "HOLD"
    confidence = round(abs(score) / 6 * 100, 1)
    return final_signal, score, confidence


def create_depth_rows(price: float, imbalance_ratio: float) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for index in range(10):
        if index < 5:
            level_price = price * (0.985 + index * 0.003)
            size = 120 + (index * 35) + (imbalance_ratio * 90)
            rows.append({"price": round(level_price, 4), "side": "bid", "size": round(size, 2)})
        else:
            level_price = price * (1.001 + (index - 5) * 0.003)
            size = 140 + ((9 - index) * 32) + ((1 - imbalance_ratio) * 85)
            rows.append({"price": round(level_price, 4), "side": "ask", "size": round(size, 2)})
    return rows


def create_candles(price: float, drift_pct: float) -> list[dict[str, Any]]:
    candles: list[dict[str, Any]] = []
    drift = drift_pct / 100
    now = datetime.now(timezone.utc).timestamp() * 1000
    for index in range(18):
        wave = math.sin(index / 2.8) * price * 0.006
        progress = (index - 8) * price * drift * 0.11
        close = max(0.0001, price + progress + wave)
        open_price = max(0.0001, close - (price * 0.004))
        high = max(open_price, close) + (price * 0.003)
        low = min(open_price, close) - (price * 0.003)
        candles.append(
            {
                "t": int(now - ((17 - index) * 60 * 60 * 1000)),
                "o": round(open_price, 4),
                "h": round(high, 4),
                "l": round(low, 4),
                "c": round(close, 4),
            }
        )
    return candles


def _agent_questions(symbol: str, agent_key: str) -> list[str]:
    title = AGENT_LABELS[agent_key].replace(" Agent", "")
    return [
        f"Why is {title} leaning this way on {symbol}?",
        f"What should I watch next from {title.lower()}?",
        f"How does {title.lower()} affect the desk view on {symbol}?",
    ]


def _agent_metric(agent_key: str, market: dict[str, Any], agent: dict[str, Any]) -> tuple[str, str]:
    if agent_key == "market":
        return "Price structure", agent["evidence"]
    if agent_key == "funding":
        return "Funding APY", f"{market['funding_apy']:.2f}%"
    if agent_key == "liquidation":
        total = agent.get("long_liquidations_usd", 0) + agent.get("short_liquidations_usd", 0)
        return "Liquidation flow", f"${total:,.0f}"
    if agent_key == "sentiment":
        return "Sentiment score", f"{agent.get('sentiment_score', 50)}/100"
    if agent_key == "narrative":
        return "Narrative confidence", agent.get("confidence", "MEDIUM")
    return "Imbalance", f"{agent.get('imbalance_ratio', 0.5) * 100:.1f}% bid"


def _agent_payload(agent_key: str, symbol: str, market: dict[str, Any]) -> dict[str, Any]:
    agent = market["agents"][agent_key]
    raw_payload = {
        "symbol": symbol,
        "price": market["price"],
        "change_24h": market["change_24h"],
        "open_interest": market["open_interest"],
        "volume_24h": market["volume_24h"],
    }
    if agent_key == "funding":
        raw_payload.update(
            {
                "annualized_rate_pct": market["funding_apy"],
                "funding_rate": market["funding_apy"] / 109500,
                "next_funding_rate": (market["funding_apy"] * 0.82) / 109500,
            }
        )
    elif agent_key == "liquidation":
        total = agent["long_liquidations_usd"] + agent["short_liquidations_usd"]
        raw_payload.update(
            {
                "long_liquidations_usd": agent["long_liquidations_usd"],
                "short_liquidations_usd": agent["short_liquidations_usd"],
                "total_liquidations_usd": total,
            }
        )
    elif agent_key == "sentiment":
        raw_payload.update(
            {
                "sentiment_score": agent["sentiment_score"],
                "mention_count_24h": agent["mention_count_24h"],
                "is_trending": agent["is_trending"],
            }
        )
    elif agent_key == "narrative":
        raw_payload.update(
            {
                "bullish_hits": agent["bullish_hits"],
                "bearish_hits": agent["bearish_hits"],
                "confidence": agent["confidence"],
            }
        )
    elif agent_key == "orderbook":
        raw_payload.update(
            {
                "imbalance_ratio": agent["imbalance_ratio"],
                "wall_alert": agent["wall_alert"],
                "depth_data": create_depth_rows(market["price"], agent["imbalance_ratio"]),
            }
        )
    return raw_payload


def build_market_documents() -> list[dict[str, Any]]:
    documents: list[dict[str, Any]] = []
    board_rows: list[dict[str, Any]] = []
    for symbol, market in MARKET_DATA.items():
        final_signal, score, confidence = compute_final_signal(market["agents"])
        bullish = sum(1 for item in market["agents"].values() if item["signal"] == "BULLISH")
        bearish = sum(1 for item in market["agents"].values() if item["signal"] == "BEARISH")
        neutral = 6 - bullish - bearish
        board_rows.append(
            {
                "symbol": symbol,
                "quick_signal": final_signal,
                "price": market["price"],
                "change_24h": market["change_24h"],
                "open_interest": market["open_interest"],
                "volume_24h": market["volume_24h"],
                "funding_apy": market["funding_apy"],
                "max_leverage": None,
            }
        )
        frontdesk_text = (
            f"{symbol} reads {final_signal} with {confidence:.0f}% conviction. "
            f"The strongest active themes are {', '.join(market['themes'][:3])}. "
            f"Price is {market['price']}, 24h change is {market['change_24h']:.2f}%, "
            f"open interest is {market['open_interest']:.0f}, volume is {market['volume_24h']:.0f}, "
            f"and funding APY is {market['funding_apy']:.2f}%."
        )
        documents.append(
            {
                "id": stable_doc_id("frontdesk", symbol),
                "text": frontdesk_text,
                "metadata": {
                    "doc_name": f"{symbol} Frontdesk Current",
                    "source": "actianexchange-seeded-market-memory",
                    "symbol": symbol,
                    "agent": "frontdesk",
                    "type": "frontdesk_current",
                    "final_signal": final_signal,
                    "score": score,
                    "confidence_pct": confidence,
                    "price": market["price"],
                    "change_24h": market["change_24h"],
                    "open_interest": market["open_interest"],
                    "volume_24h": market["volume_24h"],
                    "funding_apy": market["funding_apy"],
                    "themes": market["themes"],
                    "headlines": market["headlines"],
                    "macro_alert": market["macro_alert"],
                    "support_summary": [
                        f"{bullish} of 6 agents are bullish.",
                        f"Open interest is {market['open_interest']:.0f} while funding sits at {market['funding_apy']:.2f}% APY.",
                        market["themes"][0],
                    ],
                    "counts": {"bullish": bullish, "bearish": bearish, "neutral": neutral},
                },
            }
        )
        for agent_key, agent in market["agents"].items():
            metric_label, metric_value = _agent_metric(agent_key, market, agent)
            raw_payload = _agent_payload(agent_key, symbol, market)
            documents.append(
                {
                    "id": stable_doc_id("agent", symbol, agent_key),
                    "text": (
                        f"{symbol} {AGENT_LABELS[agent_key]} is {agent['signal']}. "
                        f"{agent['evidence']} "
                        f"Primary metric: {metric_label} = {metric_value}. "
                        f"Macro regime: {market['macro_alert']}."
                    ),
                    "metadata": {
                        "doc_name": f"{symbol} {AGENT_LABELS[agent_key]} Current",
                        "source": "actianexchange-seeded-market-memory",
                        "symbol": symbol,
                        "agent": agent_key,
                        "type": "agent_current",
                        "verdict": agent["signal"],
                        "report": agent["evidence"],
                        "overall_context": f"{AGENT_LABELS[agent_key]} is reading {symbol} from stored local Actian market memory only.",
                        "key_metric_label": metric_label,
                        "key_metric_value": metric_value,
                        "support_summary": [
                            agent["evidence"],
                            f"{metric_label}: {metric_value}",
                            market["themes"][0],
                        ],
                        "current_affairs": market["headlines"][:2],
                        "suggested_questions": _agent_questions(symbol, agent_key),
                        "raw_agent_payload": raw_payload,
                    },
                }
            )
            documents.append(
                {
                    "id": stable_doc_id("reference", symbol, agent_key),
                    "text": (
                        f"Reference memory for {symbol} {agent_key}: {agent['evidence']} "
                        f"Desk should treat this read as part of an Actian-only local market memory workflow."
                    ),
                    "metadata": {
                        "doc_name": f"{symbol} {AGENT_LABELS[agent_key]} Reference",
                        "source": "actianexchange-seeded-reference-memory",
                        "symbol": symbol,
                        "agent": agent_key,
                        "type": "agent_reference",
                    },
                }
            )

    top_rows = sorted(board_rows, key=lambda row: abs(row["change_24h"]), reverse=True)[:5]
    documents.append(
        {
            "id": stable_doc_id("frontdesk", "ALL"),
            "text": (
                "All-markets board scan. "
                f"Most active names: {', '.join(row['symbol'] for row in top_rows)}. "
                "Use this board to pivot into the strongest local Actian desk setups."
            ),
            "metadata": {
                "doc_name": "All Markets Frontdesk",
                "source": "actianexchange-seeded-market-memory",
                "symbol": "ALL",
                "agent": "frontdesk",
                "type": "board_overview",
                "markets": board_rows,
                "support_summary": [f"{row['symbol']} | {row['quick_signal']}" for row in top_rows],
            },
        }
    )
    return documents


def ensure_memory_seeded() -> bool:
    global SEEDED
    if SEEDED:
        return True
    if not memory.initialize():
        return False
    memory.upsert_documents(build_market_documents())
    SEEDED = True
    return True


def all_docs() -> list[dict[str, Any]]:
    ensure_memory_seeded()
    return memory.list_documents(limit=512)


def docs_for_symbol(symbol: str) -> list[dict[str, Any]]:
    return [
        item
        for item in all_docs()
        if isinstance(item.get("metadata"), dict) and item["metadata"].get("symbol") == symbol
    ]


def find_doc(symbol: str, agent: str, doc_type: str) -> dict[str, Any]:
    for item in docs_for_symbol(symbol):
        metadata = item.get("metadata", {})
        if metadata.get("agent") == agent and metadata.get("type") == doc_type:
            return item
    raise HTTPException(status_code=404, detail=f"Actian document missing for {symbol} {agent} {doc_type}")


def retrieval_blocks(query: str, top_k: int = 4) -> list[dict[str, Any]]:
    results = memory.hybrid_search(query, top_k=top_k)
    blocks: list[dict[str, Any]] = []
    for item in results:
        metadata = item.get("metadata", {}) if isinstance(item.get("metadata"), dict) else {}
        blocks.append(
            {
                "title": metadata.get("doc_name") or "Actian memory",
                "source": metadata.get("source") or "actianexchange-memory",
                "text": item.get("text", ""),
                "score": item.get("rrf_score", item.get("score", 0.0)),
            }
        )
    return blocks


def build_agent_signal(symbol: str, agent_key: str, market_doc: dict[str, Any]) -> dict[str, Any]:
    agent_doc = find_doc(symbol, agent_key, "agent_current")
    md = agent_doc["metadata"]
    raw = dict(md.get("raw_agent_payload", {}))
    verdict = str(md.get("verdict", "NEUTRAL")).upper()
    if agent_key == "market":
        return {
            "signal": verdict,
            "trend": verdict,
            "price": market_doc["price"],
            "change_24h": market_doc["change_24h"],
            "volume_24h": market_doc["volume_24h"],
            "open_interest": market_doc["open_interest"],
            "reason": md.get("report"),
        }
    if agent_key == "funding":
        return {
            "signal": verdict,
            "annualized_rate_pct": raw.get("annualized_rate_pct", market_doc["funding_apy"]),
            "funding_rate": raw.get("funding_rate", market_doc["funding_apy"] / 109500),
            "next_funding_rate": raw.get("next_funding_rate", market_doc["funding_apy"] / 109500),
            "reason": md.get("report"),
        }
    if agent_key == "liquidation":
        total = raw.get("total_liquidations_usd", raw.get("long_liquidations_usd", 0) + raw.get("short_liquidations_usd", 0))
        dominant = "BALANCED"
        if raw.get("short_liquidations_usd", 0) > raw.get("long_liquidations_usd", 0):
            dominant = "SHORTS"
        elif raw.get("long_liquidations_usd", 0) > raw.get("short_liquidations_usd", 0):
            dominant = "LONGS"
        return {
            "signal": verdict,
            "dominant_side": dominant,
            "long_liquidations_usd": raw.get("long_liquidations_usd", 0),
            "short_liquidations_usd": raw.get("short_liquidations_usd", 0),
            "total_liquidations_usd": total,
            "reason": md.get("report"),
        }
    if agent_key == "sentiment":
        return {
            "signal": verdict,
            "sentiment_score": raw.get("sentiment_score", 50),
            "mention_count_24h": raw.get("mention_count_24h", 0),
            "is_trending": raw.get("is_trending", False),
            "reason": md.get("report"),
        }
    if agent_key == "narrative":
        return {
            "signal": verdict,
            "confidence": raw.get("confidence", "MEDIUM"),
            "bullish_hits": raw.get("bullish_hits", 0),
            "bearish_hits": raw.get("bearish_hits", 0),
            "narrative_summary": md.get("report"),
            "reason": md.get("report"),
        }
    return {
        "signal": verdict,
        "imbalance_ratio": raw.get("imbalance_ratio", 0.5),
        "wall_alert": raw.get("wall_alert"),
        "reason": md.get("report"),
        "raw_agent_payload": {"depth_data": raw.get("depth_data", [])},
    }


def build_workspace(symbol: str, agent_key: str, final_signal: str, confidence_pct: float) -> dict[str, Any]:
    if agent_key == "frontdesk":
        doc = find_doc(symbol, "frontdesk", "frontdesk_current")
        md = doc["metadata"]
        retrieval = retrieval_blocks(f"{symbol} frontdesk {' '.join(md.get('themes', []))}", top_k=4)
        return {
            "symbol": symbol,
            "agent": "frontdesk",
            "agent_label": AGENT_LABELS["frontdesk"],
            "verdict": md.get("final_signal", final_signal),
            "overall_verdict": final_signal,
            "overall_confidence_pct": confidence_pct,
            "report": doc["text"],
            "overall_context": f"{symbol} frontdesk is assembled entirely from Actian local market memory.",
            "key_metric_label": "Desk confidence",
            "key_metric_value": f"{confidence_pct:.0f}%",
            "next_steps": [
                "Inspect the strongest specialist agent for confirmation.",
                "Use the retrieved memory blocks to understand what could invalidate the call.",
            ],
            "support_summary": md.get("support_summary", []),
            "current_affairs": md.get("headlines", []),
            "suggested_questions": [
                f"Why is the desk {final_signal} on {symbol}?",
                f"What is the strongest proof point on {symbol}?",
                f"Which agent matters most for {symbol} right now?",
            ],
            "raw_agent_payload": {"counts": md.get("counts", {})},
            "actian_context": retrieval,
            "actian_sources": [item["title"] for item in retrieval],
        }

    doc = find_doc(symbol, agent_key, "agent_current")
    md = doc["metadata"]
    retrieval = memory.retrieve_for_agent(
        symbol=symbol,
        agent_key=agent_key,
        report_text=str(md.get("report", "")),
        overall_context=str(md.get("overall_context", "")),
        top_k=4,
    )
    return {
        "symbol": symbol,
        "agent": agent_key,
        "agent_label": AGENT_LABELS[agent_key],
        "verdict": md.get("verdict", "NEUTRAL"),
        "overall_verdict": final_signal,
        "overall_confidence_pct": confidence_pct,
        "report": md.get("report", doc["text"]),
        "overall_context": md.get("overall_context", ""),
        "key_metric_label": md.get("key_metric_label", "Actian metric"),
        "key_metric_value": md.get("key_metric_value", "n/a"),
        "next_steps": [
            "Compare the retrieved memory blocks with the current desk thesis.",
            "Check whether another agent is strengthening or weakening this read.",
        ],
        "support_summary": md.get("support_summary", []),
        "current_affairs": md.get("current_affairs", []),
        "suggested_questions": md.get("suggested_questions", _agent_questions(symbol, agent_key)),
        "raw_agent_payload": md.get("raw_agent_payload", {}),
        "actian_context": retrieval,
        "actian_sources": [item["title"] for item in retrieval],
    }


def build_market_payload(symbol: str) -> dict[str, Any]:
    frontdesk_doc = find_doc(symbol, "frontdesk", "frontdesk_current")
    market_doc = frontdesk_doc["metadata"]
    agents = {agent_key: build_agent_signal(symbol, agent_key, market_doc) for agent_key in AGENT_LABELS if agent_key != "frontdesk"}
    final_signal, score, confidence_pct = compute_final_signal({key: {"signal": value.get("signal", "NEUTRAL")} for key, value in agents.items()})
    reports = {agent_key: build_workspace(symbol, agent_key, final_signal, confidence_pct) for agent_key in AGENT_LABELS}
    return {
        "symbol": symbol,
        "signal": {
            "symbol": symbol,
            "final_signal": final_signal,
            "score": score,
            "confidence_pct": confidence_pct,
            "macro_alert": market_doc.get("macro_alert"),
            "timestamp": utc_timestamp(),
            "narration": frontdesk_doc["text"],
            "reasoning": f"Actian-only desk score is {score}/6 with themes {', '.join(market_doc.get('themes', [])[:3])}.",
            "agents": agents,
            "news_context": {
                "headlines": [{"title": item, "source": "actianexchange-memory"} for item in market_doc.get("headlines", [])],
                "top_themes": market_doc.get("themes", []),
            },
            "altfins": {
                "summary_block": {
                    "altfins_view": "Actian-only desk confirmation built from local vector memory.",
                }
            },
        },
        "chart": {"symbol": symbol, "data": create_candles(market_doc["price"], market_doc["change_24h"])},
        "reports": reports,
        "team_summary": f"{symbol} is being served entirely from Actian VectorAI local memory.",
    }


def build_summary_card(symbol: str) -> dict[str, Any]:
    payload = build_market_payload(symbol)
    signal = payload["signal"]
    market = signal["agents"]["market"]
    funding = signal["agents"]["funding"]
    return {
        "symbol": symbol,
        "final_signal": signal["final_signal"],
        "confidence_pct": signal["confidence_pct"],
        "price": market["price"],
        "change_24h": market["change_24h"],
        "open_interest": market["open_interest"],
        "volume_24h": market["volume_24h"],
        "funding_apy": funding["annualized_rate_pct"],
        "narration": signal["narration"],
    }


def build_overview_payload() -> dict[str, Any]:
    summary_cards = [build_summary_card(symbol) for symbol in ("BTC-USDC", "ETH-USDC", "SOL-USDC")]
    macro_alert = next((build_market_payload(symbol)["signal"]["macro_alert"] for symbol in ("BTC-USDC", "ETH-USDC", "SOL-USDC")), None)
    return {
        "macro_alert": macro_alert,
        "timestamp": utc_timestamp(),
        "summary_cards": summary_cards,
        "status": "ok",
    }


def build_all_markets_board() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for symbol in MARKET_DATA:
        card = build_summary_card(symbol)
        rows.append(
            {
                "symbol": card["symbol"],
                "quick_signal": card["final_signal"],
                "price": card["price"],
                "change_24h": card["change_24h"],
                "open_interest": card["open_interest"],
                "volume_24h": card["volume_24h"],
                "funding_apy": card["funding_apy"],
                "max_leverage": None,
            }
        )
    return rows


def build_all_markets_workspace() -> dict[str, Any]:
    try:
        all_doc = find_doc("ALL", "frontdesk", "board_overview")
        support_summary = all_doc["metadata"].get("support_summary", [])
        report = all_doc["text"]
    except HTTPException:
        support_summary = []
        report = "All-markets board is available from local Actian market memory."
    rows = build_all_markets_board()
    retrieval = retrieval_blocks("ALL frontdesk market board local actian memory", top_k=4)
    return {
        "symbol": "ALL",
        "agent": "frontdesk",
        "agent_label": AGENT_LABELS["frontdesk"],
        "verdict": "SCAN",
        "overall_verdict": "SCAN",
        "overall_confidence_pct": 100,
        "report": report,
        "overall_context": "Use this mode to explore the locally seeded Actian market board before drilling into a single desk.",
        "key_metric_label": "Markets scanned",
        "key_metric_value": str(len(rows)),
        "next_steps": [
            "Open the cleanest market setup from the board.",
            "Compare the board leaders against the current macro regime.",
        ],
        "support_summary": support_summary or [f"{row['symbol']} | {row['quick_signal']}" for row in rows[:5]],
        "current_affairs": [],
        "suggested_questions": [
            "Recommend a new market to explore.",
            "Which board names look strongest right now?",
            "Which market has the cleanest local setup?",
        ],
        "raw_agent_payload": {"markets": rows[:5]},
        "actian_context": retrieval,
        "actian_sources": [item["title"] for item in retrieval],
    }


def answer_from_actian(question: str, workspace: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    if workspace["agent"] == "frontdesk" or workspace["symbol"] == "ALL":
        query = f"{workspace['symbol']} {workspace['agent']} {question} {workspace['report']} {workspace['overall_context']}"
        retrieval = retrieval_blocks(query, top_k=4)
    else:
        retrieval = memory.retrieve_for_agent(
            symbol=str(workspace["symbol"]),
            agent_key=str(workspace["agent"]),
            report_text=f"{workspace['report']} {question}",
            overall_context=str(workspace["overall_context"]),
            top_k=4,
        )
    refreshed = dict(workspace)
    refreshed["actian_context"] = retrieval
    refreshed["actian_sources"] = [item["title"] for item in retrieval]
    primary = retrieval[0]["text"] if retrieval else workspace["report"]
    secondary = retrieval[1]["text"] if len(retrieval) > 1 else workspace["overall_context"]
    answer = (
        f"Call: {workspace['agent_label']} is {workspace['verdict']}.\n"
        f"Question focus: {question}\n"
        f"Actian memory: {primary}\n"
        f"Desk answer: {secondary}\n"
        f"Next: {(workspace.get('next_steps') or ['Continue tracking this agent against the broader desk.'])[0]}"
    )
    return answer, refreshed


@app.on_event("startup")
async def startup_event() -> None:
    ensure_memory_seeded()


@app.get("/api/health")
async def health() -> dict[str, Any]:
    ready = ensure_memory_seeded()
    return {
        "status": "ok" if ready else "degraded",
        "timestamp": utc_timestamp(),
        "engine": "Actian VectorAI",
        "mode": "local-actian-only",
    }


@app.get("/api/dashboard/overview")
async def dashboard_overview() -> dict[str, Any]:
    return build_overview_payload()


@app.get("/api/dashboard/all-markets")
async def dashboard_all_markets() -> dict[str, Any]:
    return {
        "timestamp": utc_timestamp(),
        "all_markets_board": build_all_markets_board(),
        "status": "ok",
    }


@app.get("/api/dashboard/all-markets/workspace")
async def dashboard_all_markets_workspace() -> dict[str, Any]:
    return {
        "timestamp": utc_timestamp(),
        "workspace": build_all_markets_workspace(),
        "all_markets_board": build_all_markets_board(),
    }


@app.get("/api/dashboard/market/{symbol}")
async def dashboard_market(symbol: str) -> dict[str, Any]:
    return build_market_payload(normalize_symbol(symbol))


@app.post("/api/agent/ask")
async def agent_ask(request: AgentChatRequest) -> dict[str, Any]:
    agent_key = validate_agent_key(request.agent)
    if request.symbol.strip().upper() == "ALL":
        workspace = build_all_markets_workspace()
        answer, refreshed = answer_from_actian(request.question.strip(), workspace)
        return {
            "question": request.question,
            "answer": answer,
            "workspace": refreshed,
            "symbol": "ALL",
            "agent": "frontdesk",
            "overall_verdict": "SCAN",
        }
    symbol = normalize_symbol(request.symbol)
    payload = build_market_payload(symbol)
    workspace = payload["reports"]["frontdesk" if agent_key == "frontdesk" else agent_key]
    answer, refreshed = answer_from_actian(request.question.strip(), workspace)
    return {
        "question": request.question,
        "answer": answer,
        "workspace": refreshed,
        "symbol": symbol,
        "agent": agent_key,
        "overall_verdict": payload["signal"]["final_signal"],
    }


@app.get("/api/markets")
async def markets() -> dict[str, Any]:
    return {"markets": list(MARKET_DATA.keys()), "timestamp": utc_timestamp()}


@app.get("/api/chart/{symbol}")
async def chart(symbol: str) -> dict[str, Any]:
    normalized = normalize_symbol(symbol)
    market = MARKЕТ_DATA[normalized] if False else None
    payload = build_market_payload(normalized)
    return payload["chart"]


@app.get("/api/signal/{symbol}")
async def signal(symbol: str) -> dict[str, Any]:
    return build_market_payload(normalize_symbol(symbol))["signal"]


@app.get("/api/agents/{symbol}")
async def agents(symbol: str) -> dict[str, Any]:
    payload = build_market_payload(normalize_symbol(symbol))
    return {"symbol": payload["symbol"], "reports": payload["reports"], "timestamp": utc_timestamp()}


@app.get("/")
async def index() -> FileResponse:
    index_path = UI_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Dashboard index not found")
    return FileResponse(index_path)


@app.get("/style.css")
async def style() -> FileResponse:
    style_path = UI_DIR / "style.css"
    if not style_path.exists():
        raise HTTPException(status_code=404, detail="Dashboard stylesheet not found")
    return FileResponse(style_path)


@app.get("/script.js")
async def script() -> FileResponse:
    script_path = UI_DIR / "script.js"
    if not script_path.exists():
        raise HTTPException(status_code=404, detail="Dashboard script not found")
    return FileResponse(script_path)
