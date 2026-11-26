"""Intent classification: LLM structured output with deterministic fallback."""
from __future__ import annotations

import logging
import re

from .config import get_settings
from .schemas import IntentResult

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are the intent classifier of a product assistant.
Return ONLY the structured fields.

intents:
- get_product_details : show / describe a product
- check_inventory     : availability / stock
- calculate_price     : price / cost / total for a quantity
- update_quantity     : user CHANGES an existing quantity ("change quantity to 3", "make it 10")
- unknown             : anything else, or a bare reply that only supplies a missing value

Rules:
- product_id: uppercase like P101, only if explicitly mentioned in THIS message.
- quantity: integer; convert words ("five" -> 5). Only if mentioned in THIS message.
- Short replies such as "5" or "P101" are answers to a previous question:
  use intent "unknown" and fill the value.

Conversation context: product_id={product_id}, quantity={quantity}, pending_intent={pending_intent}
"""

_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15,
    "twenty": 20,
}
_PID = re.compile(r"\bP\d{3,}\b", re.I)
_QTY = re.compile(r"\b(\d+|" + "|".join(_WORDS) + r")\b", re.I)


def rule_based_intent(text: str) -> IntentResult:
    pid_match = _PID.search(text)
    product_id = pid_match.group(0).upper() if pid_match else None

    stripped = _PID.sub(" ", text)
    q = _QTY.search(stripped)
    quantity = None
    if q:
        tok = q.group(1).lower()
        quantity = int(tok) if tok.isdigit() else _WORDS[tok]

    t = text.lower()
    if re.search(r"\b(change|update|set|make it|modify)\b", t) and re.search(
        r"\b(quantity|qty|units?)\b|\bto\b", t
    ):
        intent = "update_quantity"
    elif re.search(r"how much|price|cost|total", t):
        intent = "calculate_price"
    elif re.search(r"availab|in stock|stock|inventory", t):
        intent = "check_inventory"
    elif re.search(r"\b(show|details?|info|tell me|describe|check)\b", t) and product_id:
        intent = "get_product_details"
    else:
        intent = "unknown"
    return IntentResult(intent=intent, product_id=product_id, quantity=quantity)


def build_llm(method: str):
    """Chat model bound to the IntentResult schema (provider chosen via LLM_PROVIDER)."""
    cfg = get_settings()
    if cfg.provider == "groq":
        from langchain_groq import ChatGroq

        llm = ChatGroq(model=cfg.model, temperature=0)
    elif cfg.provider == "openai":
        from langchain_groq import ChatGroq
        # pip install langchain-openai

        llm = ChatGroq(model=cfg.model, temperature=0)
    else:
        raise ValueError(f"Unsupported LLM_PROVIDER: {cfg.provider}")
    return llm.with_structured_output(IntentResult, method=method)


def _sanitize(r: IntentResult, text: str) -> IntentResult:
    """Never trust the model blindly: drop IDs that are malformed or not in the message."""
    pid = r.product_id.strip().upper() if r.product_id else None
    if pid and (not _PID.fullmatch(pid) or pid not in text.upper()):
        pid = None
    return r.model_copy(update={"product_id": pid})


def llm_intent(text: str, context: dict) -> IntentResult:
    messages = [("system", SYSTEM_PROMPT.format(**context)), ("human", text)]
    last_exc: Exception | None = None
    # json_schema is strictest; function_calling is the widest-supported fallback
    for method in ("json_schema", "function_calling"):
        try:
            result = build_llm(method).invoke(messages)
            if isinstance(result, IntentResult):
                return _sanitize(result, text)
            last_exc = TypeError(f"Unexpected structured output: {type(result)}")
        except Exception as exc:
            last_exc = exc
            log.info("structured output via %s failed: %s", method, exc)
    raise last_exc  # type: ignore[misc]


def classify(text: str, context: dict) -> IntentResult:
    if get_settings().use_llm:
        try:
            result = llm_intent(text, context)
            log.info("intent via LLM: %s", result)
            return result
        except Exception as exc:  # network, quota, parsing ...
            log.warning("LLM intent failed (%s); using rule-based fallback", exc)
    result = rule_based_intent(text)
    log.info("intent via rules: %s", result)
    return result
