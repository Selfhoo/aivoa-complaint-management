def test_health(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_extract_from_text(client):
    resp = client.post(
        "/api/complaints/extract",
        json={"raw_text": "Sample complaint about a defective batch of tablets."},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["extracted"]["product_name"] == "Test Tablet 500mg"
    assert body["completeness_score"] > 0
    # completeness was high enough (fake_llm returns narrative_score=80) so the
    # gate should have let the graph continue on to risk classification
    assert body["gated"] is False
    assert body["extracted"]["initial_severity"] == "Major"


def test_create_list_get_update_delete_complaint(client):
    create_resp = client.post(
        "/api/complaints",
        json={
            "complaint_source": "Email",
            "customer_name": "Acme Distributors",
            "product_name": "Test Tablet 500mg",
            "batch_lot_number": "TST-2026-001",
            "complaint_type": "Product Quality Defect",
            "complaint_date": "2026-07-01",
            "description": "Test description",
            "initial_severity": "Major",
            "priority": "Medium",
        },
    )
    assert create_resp.status_code == 201
    created = create_resp.json()
    assert created["complaint_number"].startswith("CMP-")
    assert created["status"] == "Pending Triage"
    complaint_id = created["id"]

    list_resp = client.get("/api/complaints")
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1

    # filter by severity uses the query param value directly, so this also
    # exercises the enum .value storage fix in models.py
    filtered = client.get("/api/complaints", params={"severity": "Major"})
    assert filtered.json()["total"] == 1

    get_resp = client.get(f"/api/complaints/{complaint_id}")
    assert get_resp.status_code == 200

    update_resp = client.put(f"/api/complaints/{complaint_id}", json={"status": "Closed"})
    assert update_resp.status_code == 200
    assert update_resp.json()["status"] == "Closed"

    delete_resp = client.delete(f"/api/complaints/{complaint_id}")
    assert delete_resp.status_code == 204

    assert client.get(f"/api/complaints/{complaint_id}").status_code == 404


def test_analyze_complaint(client):
    create_resp = client.post(
        "/api/complaints",
        json={
            "complaint_source": "Email",
            "customer_name": "Acme Distributors",
            "product_name": "Test Tablet 500mg",
            "batch_lot_number": "TST-2026-001",
            "complaint_type": "Product Quality Defect",
            "complaint_date": "2026-07-01",
            "description": "Test description",
        },
    )
    complaint_id = create_resp.json()["id"]

    analyze_resp = client.post(f"/api/complaints/{complaint_id}/analyze")
    assert analyze_resp.status_code == 200
    body = analyze_resp.json()
    assert body["duplicate_matches"] == []
    assert body["root_cause_suggestions"][0]["category"] == "Manufacturing Process Deviation"
    assert body["capa_recommendations"]["recommended_owner"] == "Quality Assurance"
    assert "test summary" in body["ai_summary"].lower()

    # status should have advanced from Pending Triage -> Under Investigation
    complaint = client.get(f"/api/complaints/{complaint_id}").json()
    assert complaint["status"] == "Under Investigation"


def test_chat(client):
    resp = client.post(
        "/api/chat",
        json={"message": "What should I check first?", "thread_id": "test-thread-1"},
    )
    assert resp.status_code == 200
    assert resp.json()["reply"]
