from datetime import datetime

from flask import Blueprint, jsonify, request

from backend.services.chatbot_engine import handle_chat_message
from backend.services.state import store
from backend.utils.helpers import sanitize_for_json

chatbot_bp = Blueprint("chatbot", __name__, url_prefix="/api/chat")


@chatbot_bp.route("", methods=["POST"])
def chat():
    payload = request.get_json(silent=True) or {}
    message = str(payload.get("message", "")).strip()
    if not message:
        return jsonify({"error": "Message cannot be empty."}), 400
    if not store.has_dataset():
        return jsonify({
            "role": "assistant",
            "content": "Please upload a sales CSV dataset first so I can analyse your real business data.",
            "intent": "no_dataset",
            "confidence": 1.0,
            "timestamp": datetime.now().isoformat(timespec="seconds"),
        }), 200

    user_entry = {
        "role": "user",
        "content": message,
        "timestamp": datetime.now().isoformat(timespec="seconds"),
    }
    reply = handle_chat_message(
        message=message,
        df=store.cleaned_df,
        context_dict=store.chat_context,
        currency=store.currency_symbol,
    )
    store.chat_history.append(user_entry)
    store.chat_history.append(reply)
    return jsonify(sanitize_for_json(reply)), 200


@chatbot_bp.route("/history", methods=["GET"])
def chat_history():
    return jsonify(sanitize_for_json({"history": store.chat_history})), 200


@chatbot_bp.route("/history", methods=["DELETE"])
def clear_chat_history():
    store.reset_chat()
    return jsonify({"message": "Conversation history and context cleared."}), 200
