import io
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import create_app
from backend.services.intent_classifier import OUT_OF_SCOPE_MESSAGE
from backend.services.state import store

SAMPLE_CSV_1 = """Order ID,Order Date,Product Name,Product Category,Item Quantity,Unit Price,Total Amount,Cost,Customer ID,Customer Name,Region
O1,2025-01-10,Laptop,Electronics,2,50000,100000,75000,C1,Alice,North
O2,2025-01-15,Headphones,Electronics,5,2000,10000,6000,C2,Bob,South
O3,2025-02-12,Laptop,Electronics,1,50000,50000,37500,C1,Alice,North
O4,2025-03-08,Chair,Furniture,10,3000,30000,32000,C3,Carol,East
O4,2025-03-08,Chair,Furniture,10,3000,30000,32000,C3,Carol,East
O5,2025-04-20,Desk,Furniture,4,8000,32000,22000,C2,Bob,South
O6,bad-date,Desk,Furniture,1,8000,8000,5500,C4,Dan,West
"""

SAMPLE_RETAIL_PATH = ROOT.parent / "data" / "retail_sales.csv"


@pytest.fixture
def client():
    store.clear()
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c
    store.clear()


def test_health_and_empty_state(client):
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/dataset").get_json()["loaded"] is False
    assert client.get("/api/dashboard/summary").status_code == 404
    assert client.get("/api/analytics/sales").status_code == 404


def test_upload_custom_csv_mapping_and_validation(client):
    res = client.post(
        "/api/upload",
        data={"file": (io.BytesIO(SAMPLE_CSV_1.encode("utf-8")), "custom_sales.csv")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    ds = res.get_json()["dataset"]
    assert ds["loaded"] is True
    assert ds["validation"]["duplicate_rows"] == 1
    assert ds["validation"]["invalid_dates"] == 1
    assert ds["mapped_columns"]["revenue"] == "Total Amount"
    assert ds["mapped_columns"]["quantity"] == "Item Quantity"

    # Verify KPI math matches Pandas directly (O4 duplicate dropped)
    # 100000 + 10000 + 50000 + 30000 + 32000 + 8000 = 230000
    summary = client.get("/api/dashboard/summary").get_json()["kpis"]
    assert summary["total_revenue"] == 230000.0
    assert summary["total_orders"] == 6

    # Check profit: revenue - cost = 230000 - (75000+6000+37500+32000+22000+5500) = 52000
    prof = client.get("/api/analytics/profit").get_json()
    assert prof["available"] is True
    assert prof["total_profit"] == 52000.0
    assert any(p["name"] == "Chair" for p in prof["loss_making_products"])

    # Customer analytics
    cust = client.get("/api/analytics/customers").get_json()
    assert cust["available"] is True
    assert cust["unique_customers"] == 4
    assert cust["repeat_customers"] == 2

    # Insights
    ins = client.get("/api/insights").get_json()["insights"]
    assert len(ins["highlights"]) >= 1
    assert len(ins["risks"]) >= 1

    # Preview
    prev = client.get("/api/dataset/preview?limit=20").get_json()
    assert prev["shown_rows"] == 7


def test_chatbot_calculations_context_and_guardrails(client):
    client.post(
        "/api/upload",
        data={"file": (io.BytesIO(SAMPLE_CSV_1.encode("utf-8")), "custom_sales.csv")},
        content_type="multipart/form-data",
    )

    # 1. Exact total revenue
    r1 = client.post("/api/chat", json={"message": "What is my total revenue?"}).get_json()
    assert "230,000" in r1["content"]

    # 2. Top product
    r2 = client.post("/api/chat", json={"message": "Which product generated the highest revenue?"}).get_json()
    assert "Laptop" in r2["content"]

    # 3. Follow-up: "How much?"
    r3 = client.post("/api/chat", json={"message": "How much?"}).get_json()
    assert "Laptop" in r3["content"] and "150,000" in r3["content"]

    # 4. Follow-up: "Compare it with the second-best product."
    r4 = client.post("/api/chat", json={"message": "Compare it with the second-best product."}).get_json()
    assert "Laptop" in r4["content"] and "Desk" in r4["content"]

    # 5. Out-of-scope guardrail
    r5 = client.post("/api/chat", json={"message": "What is the weather in Tokyo tomorrow?"}).get_json()
    assert r5["content"] == OUT_OF_SCOPE_MESSAGE

    # 6. Full report
    r6 = client.post("/api/chat", json={"message": "Give me a complete business performance report."}).get_json()
    assert "Executive Business Performance Report" in r6["content"]


def test_reports_and_security(client):
    client.post(
        "/api/upload",
        data={"file": (io.BytesIO(SAMPLE_CSV_1.encode("utf-8")), "custom_sales.csv")},
        content_type="multipart/form-data",
    )

    # PDF generation & download
    pdf_res = client.post("/api/reports/generate", json={"format": "pdf"})
    assert pdf_res.status_code == 200
    pdf_url = pdf_res.get_json()["download_url"]
    dl = client.get(pdf_url)
    assert dl.status_code == 200
    assert dl.data.startswith(b"%PDF")

    # CSV export
    csv_res = client.post("/api/reports/generate", json={"format": "csv", "type": "products"})
    assert csv_res.status_code == 200
    dl_csv = client.get(csv_res.get_json()["download_url"])
    assert dl_csv.status_code == 200
    assert b"Laptop" in dl_csv.data

    # Path traversal blocked
    assert client.get("/api/reports/download/..%2Fapp.py").status_code in (400, 404)

    # Reject non-CSV upload
    bad = client.post(
        "/api/upload",
        data={"file": (io.BytesIO(b"hello"), "notes.txt")},
        content_type="multipart/form-data",
    )
    assert bad.status_code == 400


def test_dataset_replacement_resets_chat_and_supports_retail_csv(client):
    if not SAMPLE_RETAIL_PATH.exists():
        pytest.skip("retail_sales.csv not present")
    client.post(
        "/api/upload",
        data={"file": (io.BytesIO(SAMPLE_CSV_1.encode("utf-8")), "first.csv")},
        content_type="multipart/form-data",
    )
    client.post("/api/chat", json={"message": "What is my total revenue?"})
    assert len(client.get("/api/chat/history").get_json()["history"]) == 2

    # Replace dataset
    raw = SAMPLE_RETAIL_PATH.read_bytes()
    res = client.post(
        "/api/upload",
        data={"file": (io.BytesIO(raw), "retail_sales.csv")},
        content_type="multipart/form-data",
    )
    assert res.status_code == 200
    # Chat history MUST reset on dataset change
    assert client.get("/api/chat/history").get_json()["history"] == []

    # Forecast available on 6-month dataset
    sales = client.get("/api/analytics/sales").get_json()
    assert sales["forecast"]["available"] is True
    assert len(sales["forecast"]["predictions"]) == 3

    # Delete dataset clears everything
    assert client.delete("/api/dataset").status_code == 200
    assert client.get("/api/dataset").get_json()["loaded"] is False
