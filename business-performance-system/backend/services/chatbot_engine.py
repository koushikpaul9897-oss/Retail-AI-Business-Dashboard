from datetime import datetime
from typing import Any, Dict

import pandas as pd

from backend.services.business_context import BusinessContext
from backend.services.intent_classifier import classify_intent
from backend.services.query_processor import process_query
from backend.services.response_generator import generate_response


def handle_chat_message(
    message: str,
    df: pd.DataFrame,
    context_dict: Dict[str, Any],
    currency: str = "₹",
) -> Dict[str, Any]:
    """Run the full local conversational BI pipeline (no external AI APIs)."""
    context = BusinessContext(context_dict)
    has_ctx = bool(context.last_entity_name or context.last_ranked_entities)
    intent, confidence = classify_intent(message, has_context=has_ctx)
    calc_result = process_query(intent, message, df, context, currency=currency)
    reply_text = generate_response(calc_result, currency=currency)

    return {
        "role": "assistant",
        "content": reply_text,
        "intent": intent,
        "confidence": confidence,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }
