import re
from typing import Dict, List, Tuple

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

OUT_OF_SCOPE_MESSAGE = (
    "I am your Business Intelligence Assistant. I can only help analyse your "
    "uploaded business dataset and provide business performance insights."
)

# Representative training utterances for TF-IDF similarity fallback
INTENT_EXAMPLES: Dict[str, List[str]] = {
    "total_revenue": [
        "what is my total revenue", "how much revenue did we make",
        "show total sales revenue", "overall revenue", "total turnover",
    ],
    "total_profit": [
        "how much profit did I make", "what is my total profit",
        "net profit", "profit margin", "overall profitability",
    ],
    "total_orders": [
        "how many orders", "total orders count", "number of orders",
        "average order value", "what is my aov", "units sold",
    ],
    "top_product_revenue": [
        "which product generated the highest revenue", "best revenue product",
        "top earning product", "highest revenue product", "top products by revenue",
    ],
    "top_product_sales": [
        "which product sells the most", "best selling product",
        "most sold product", "highest selling product", "top selling item",
    ],
    "top_product_profit": [
        "which product generates the highest profit", "most profitable product",
        "top profit product", "best margin product", "profit by product",
    ],
    "underperforming_products": [
        "which products are underperforming", "worst performing products",
        "lowest selling products", "loss making products", "losing profitability",
        "where is my business losing profitability", "lowest profit products",
    ],
    "top_region": [
        "which region performs best", "best region", "top region",
        "regional sales", "sales by region", "regional profitability",
    ],
    "category_performance": [
        "which category performs best", "sales by category",
        "category performance", "most profitable category", "top category",
    ],
    "best_month": [
        "what was my best performing month", "highest revenue month",
        "peak month", "worst month", "lowest month",
    ],
    "monthly_trends": [
        "show my monthly sales trends", "analyse monthly sales trends",
        "sales trend over time", "revenue trend", "growth trends", "forecast",
    ],
    "customer_insights": [
        "who are my top customers", "customer insights", "repeat customers",
        "unique customers", "customer retention", "average customer spend",
    ],
    "compare_products": [
        "compare two products", "compare product a and product b",
        "compare it with the second best product", "vs", "difference between products",
    ],
    "risks": [
        "identify business risks", "what are my business risks",
        "problems in my business", "warnings", "declining performance",
    ],
    "opportunities": [
        "what are my biggest growth opportunities", "identify my biggest revenue opportunities",
        "how to grow revenue", "opportunities", "recommendations", "strategic advice",
    ],
    "full_report": [
        "give me a complete business performance report", "generate a detailed business report",
        "analyse my overall business performance", "overall summary", "executive summary",
    ],
    "followup_amount": [
        "how much", "what is the value", "how much revenue", "how much profit",
        "what is its value", "tell me the exact amount",
    ],
    "greeting": [
        "hello", "hi", "hey", "good morning", "help", "what can you do",
    ],
}

# Build TF-IDF index once at import time (purely local, no external APIs)
_CORPUS_TEXTS: List[str] = []
_CORPUS_INTENTS: List[str] = []
for _intent, _phrases in INTENT_EXAMPLES.items():
    for _p in _phrases:
        _CORPUS_TEXTS.append(_p)
        _CORPUS_INTENTS.append(_intent)

_VECTORIZER = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
_MATRIX = _VECTORIZER.fit_transform(_CORPUS_TEXTS)

# Business domain vocabulary check to reject clearly unrelated questions
BUSINESS_KEYWORDS = {
    "revenue", "sales", "sale", "profit", "margin", "cost", "expense", "order",
    "orders", "aov", "unit", "units", "product", "products", "item", "items",
    "category", "categories", "region", "regions", "city", "customer", "customers",
    "client", "month", "months", "monthly", "weekly", "daily", "yearly", "year",
    "trend", "trends", "growth", "decline", "forecast", "predict", "prediction",
    "compare", "comparison", "vs", "versus", "best", "top", "highest", "lowest",
    "worst", "underperform", "underperforming", "loss", "losing", "risk", "risks",
    "opportunity", "opportunities", "recommend", "recommendation", "recommendations",
    "advice", "strategy", "report", "summary", "performance", "business", "dataset",
    "data", "analyse", "analyze", "analysis", "insight", "insights", "how much",
    "second", "rating", "retention", "repeat", "spend", "spending", "hello", "hi",
    "hey", "help", "what can you do",
}


def classify_intent(query: str, has_context: bool = False) -> Tuple[str, float]:
    """Classify a user query into a supported BI intent using rules + TF-IDF."""
    text = re.sub(r"\s+", " ", (query or "").strip().lower())
    if not text:
        return "out_of_scope", 0.0

    # 1. Exact/short greeting
    if re.fullmatch(r"(hi|hello|hey|good morning|good afternoon|good evening|help|what can you do\??)", text):
        return "greeting", 1.0

    # 2. Contextual follow-up detection
    if has_context:
        if re.search(r"\b(compare|comparison)\b.*\b(second|2nd|next|runner|previous|it)\b", text):
            return "compare_products", 0.96
        if re.fullmatch(r"(how much\??|how many\??|what value\??|exact amount\??|what about profit\??|and profit\??|how much profit\??|how much revenue\??|what is its (revenue|profit|margin|share)\??)", text):
            return "followup_amount", 0.96

    # 3. High-precision regex rules
    if re.search(r"\b(compare|versus| vs\.? )\b", text):
        return "compare_products", 0.94
    if re.search(r"\b(complete|detailed|full|overall)\b.*\b(report|summary|performance|analysis|analyse|analyze)\b", text):
        return "full_report", 0.93
    if re.search(r"\b(risk|risks|threat|threats|danger|red flag|warning|problem)\b", text):
        return "risks", 0.92
    if re.search(r"\b(opportunit|grow my|growth|recommend|suggest|advice|improve)\b", text):
        return "opportunities", 0.91
    if re.search(r"\b(underperform|worst|lowest|bottom|loss[\s-]making|losing profitability|losing money|weakest)\b", text):
        return "underperforming_products", 0.92
    if re.search(r"\b(trend|trends|over time|monthly sales|forecast|predict|projection|seasonal)\b", text):
        return "monthly_trends", 0.90
    if re.search(r"\b(best|top|highest|peak|worst)\b.*\b(month|months|period)\b", text):
        return "best_month", 0.92
    if re.search(r"\b(region|regions|regional|territory|zone|city|cities)\b", text):
        return "top_region", 0.90
    if re.search(r"\b(category|categories|department)\b", text):
        return "category_performance", 0.90
    if re.search(r"\b(customer|customers|buyer|buyers|client|clients|repeat|retention)\b", text):
        return "customer_insights", 0.90
    if re.search(r"\b(product|products|item|items)\b", text):
        if re.search(r"\b(profit|profitable|margin)\b", text):
            return "top_product_profit", 0.91
        if re.search(r"\b(sell|sells|selling|sold|units|quantity|volume)\b", text):
            return "top_product_sales", 0.91
        return "top_product_revenue", 0.88
    if re.search(r"\b(average order value|aov|how many orders|total orders|units sold|unit count)\b", text):
        return "total_orders", 0.90
    if re.search(r"\b(profit|profits|profitability|margin|earnings|net income)\b", text):
        return "total_profit", 0.88
    if re.search(r"\b(revenue|total sales|sales|turnover|income)\b", text):
        return "total_revenue", 0.86

    # 4. TF-IDF similarity fallback
    q_vec = _VECTORIZER.transform([text])
    sims = cosine_similarity(q_vec, _MATRIX).ravel()
    best_idx = int(sims.argmax())
    best_score = float(sims[best_idx])

    tokens = set(re.findall(r"[a-z]+", text))
    has_domain_word = bool(tokens & BUSINESS_KEYWORDS) or any(kw in text for kw in ["how much", "what can you do"])

    if best_score >= 0.38 and has_domain_word:
        return _CORPUS_INTENTS[best_idx], round(best_score, 3)

    if has_domain_word and best_score >= 0.22:
        return _CORPUS_INTENTS[best_idx], round(best_score, 3)

    return "out_of_scope", round(best_score, 3)
