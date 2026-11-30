from datetime import date, timedelta
from pathlib import Path
from fastapi.testclient import TestClient

from app.database import get_db, get_db_context, init_db
from app.main import create_app
from app.seed import seed_database


def make_test_client(tmp_path: Path) -> TestClient:
    db_file = tmp_path / "test_anvaya.db"
    init_db(db_file)
    seed_database(db_path=db_file)

    app = create_app()

    def override_get_db():
        with get_db_context(db_file) as conn:
            yield conn

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_health_and_idempotent_seeding(tmp_path: Path):
    db_file = tmp_path / "seed_test.db"
    init_db(db_file)
    assert seed_database(db_path=db_file) is True
    assert seed_database(db_path=db_file) is False  # Idempotent

    client = make_test_client(tmp_path)
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert health.json()["app"] == "ANVAYA"

    beneficiaries = client.get("/api/beneficiaries").json()
    assert len(beneficiaries) >= 5
    names = {b["name"] for b in beneficiaries}
    assert {"Lakshmi", "Meena", "Ravi", "Asha", "Sita"}.issubset(names)


def test_unconfirmed_visit_is_rejected_and_confirmed_visit_creates_followup(tmp_path: Path):
    client = make_test_client(tmp_path)
    today_str = date.today().isoformat()
    next_friday = (date.today() + timedelta(days=5)).isoformat()

    # Reject without explicit confirmation
    unconfirmed = client.post(
        "/api/visits",
        json={
            "beneficiary_name": "Lakshmi",
            "visit_date": today_str,
            "visit_category": "maternal_health",
            "pregnancy_months": 7,
            "notes": "ANC check",
            "follow_up_date": next_friday,
            "confirmed": False,
        },
    )
    assert unconfirmed.status_code == 400

    # Save with explicit confirmation
    confirmed = client.post(
        "/api/visits",
        json={
            "beneficiary_name": "Lakshmi",
            "visit_date": today_str,
            "visit_category": "maternal_health",
            "pregnancy_months": 7,
            "notes": "Seven months pregnant; check-up on Friday.",
            "follow_up_date": next_friday,
            "confirmed": True,
            "raw_transcript": "I visited Lakshmi today. She is seven months pregnant and needs a check-up on Friday.",
            "language": "en-IN",
        },
    )
    assert confirmed.status_code == 201
    payload = confirmed.json()
    assert payload["visit"]["beneficiary_name"] == "Lakshmi"
    assert payload["follow_up"] is not None
    assert payload["follow_up"]["due_date"] == next_friday

    # Verify follow-up appears in followups list and can be completed
    followups = client.get("/api/followups").json()
    created_fup = next(f for f in followups if f["id"] == payload["follow_up"]["id"])
    assert created_fup["status"] == "pending"

    completed = client.post(f"/api/followups/{created_fup['id']}/complete")
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"
    assert completed.json()["bucket"] == "completed"


def test_new_beneficiary_requires_flag_and_voice_queries_use_database(tmp_path: Path):
    client = make_test_client(tmp_path)
    today_str = date.today().isoformat()

    # Unknown beneficiary without create_new_beneficiary should return 409
    missing_res = client.post(
        "/api/visits",
        json={
            "beneficiary_name": "Kavya",
            "visit_date": today_str,
            "visit_category": "maternal_health",
            "notes": "First home visit",
            "confirmed": True,
            "create_new_beneficiary": False,
        },
    )
    assert missing_res.status_code == 409

    # With create_new_beneficiary=True it creates Kavya and saves visit
    ok_res = client.post(
        "/api/visits",
        json={
            "beneficiary_name": "Kavya",
            "visit_date": today_str,
            "visit_category": "maternal_health",
            "notes": "First home visit",
            "confirmed": True,
            "create_new_beneficiary": True,
            "new_beneficiary_village": "Hebbale",
        },
    )
    assert ok_res.status_code == 201
    assert ok_res.json()["created_new_beneficiary"] is True

    # Voice queries against SQLite
    for utterance, expected_type in [
        ("Who needs a follow-up this week?", "followups_week"),
        ("Give me a summary of today's visits.", "today_summary"),
        ("Show me Lakshmi's details.", "beneficiary_detail"),
        ("Show my recent visits.", "recent_visits"),
        ("What are my pending reminders?", "pending_reminders"),
    ]:
        res = client.post(
            "/api/voice/parse",
            json={"transcript": utterance, "language": "en-IN"},
        )
        assert res.status_code == 200
        body = res.json()
        assert body["query_result"]["type"] == expected_type
        assert len(body["spoken_reply"]) > 10


def test_voice_transcribe_endpoint_validation_and_mocked_whisper(tmp_path: Path, monkeypatch):
    from app.routers import voice as voice_router

    client = make_test_client(tmp_path)

    # Empty audio must return 400
    empty_res = client.post(
        "/api/voice/transcribe",
        files={"audio": ("empty.webm", b"", "audio/webm")},
        data={"language": "en-IN"},
    )
    assert empty_res.status_code == 400

    # Valid audio calls transcriber and returns structured transcript
    monkeypatch.setattr(
        voice_router,
        "transcribe_audio_bytes",
        lambda audio_bytes, filename, language: {
            "transcript": "I visited Lakshmi today.",
            "confidence": 0.91,
            "detected_language": "en",
            "engine": "faster-whisper-base",
        },
    )
    ok_res = client.post(
        "/api/voice/transcribe",
        files={"audio": ("sample.webm", b"WEBM_FAKE_BYTES", "audio/webm")},
        data={"language": "en-IN"},
    )
    assert ok_res.status_code == 200
    assert ok_res.json()["transcript"] == "I visited Lakshmi today."
    assert ok_res.json()["engine"] == "faster-whisper-base"


def test_export_visits_register_csv(tmp_path: Path):
    client = make_test_client(tmp_path)
    res = client.get("/api/visits/export")
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]
    assert "anvaya-asha-register.csv" in res.headers["content-disposition"]
    body = res.text
    assert "Beneficiary Name" in body
    assert "Lakshmi" in body
    assert "Meena" in body


def test_reschedule_followup_updates_due_date_and_beneficiary(tmp_path: Path):
    client = make_test_client(tmp_path)
    followups = client.get("/api/followups").json()
    target = next(f for f in followups if f["status"] == "pending")
    new_date = (date.today() + timedelta(days=6)).isoformat()

    res = client.post(
        f"/api/followups/{target['id']}/reschedule",
        json={"due_date": new_date},
    )
    assert res.status_code == 200
    assert res.json()["due_date"] == new_date
    assert res.json()["bucket"] == "upcoming"


def test_regional_voice_query_replies(tmp_path: Path):
    client = make_test_client(tmp_path)
    hi_res = client.post(
        "/api/voice/parse",
        json={"transcript": "Who needs a follow-up this week?", "language": "hi-IN"},
    )
    assert hi_res.status_code == 200
    assert "फ़ॉलो-अप" in hi_res.json()["spoken_reply"]

    kn_res = client.post(
        "/api/voice/parse",
        json={"transcript": "What are my pending reminders?", "language": "kn-IN"},
    )
    assert kn_res.status_code == 200
    assert "ಬಾಕಿ" in kn_res.json()["spoken_reply"]


def test_clinical_vitals_persistence_and_vaccine_completion(tmp_path: Path):
    client = make_test_client(tmp_path)
    today_str = date.today().isoformat()

    # Save visit with BP, IFA tablets, and danger signs
    res = client.post(
        "/api/visits",
        json={
            "beneficiary_name": "Lakshmi",
            "visit_date": today_str,
            "visit_category": "maternal_health",
            "pregnancy_months": 7,
            "blood_pressure": "145/95",
            "ifa_tablets": 30,
            "danger_signs": "High BP (145/95), Swelling / Edema",
            "risk_level": "high",
            "notes": "High BP alert recorded.",
            "confirmed": True,
        },
    )
    assert res.status_code == 201
    v = res.json()["visit"]
    assert v["blood_pressure"] == "145/95"
    assert v["ifa_tablets"] == 30
    assert v["risk_level"] == "high"

    # Ravi (BEN-003) should have UIP vaccines seeded and completable
    ravi = client.get("/api/beneficiaries/BEN-003").json()
    assert len(ravi["immunisations"]) >= 4
    due_vaccine = next(im for im in ravi["immunisations"] if im["status"] == "due")
    comp = client.post(f"/api/beneficiaries/BEN-003/vaccines/{due_vaccine['id']}/complete")
    assert comp.status_code == 200
    assert comp.json()["status"] == "completed"
    assert comp.json()["administered_date"] == today_str


def test_duplicate_detection_briefing_reports_and_visit_update(tmp_path: Path):
    client = make_test_client(tmp_path)
    today_str = date.today().isoformat()

    # Sita already has a seeded visit today -> duplicate check detects it
    dup_check = client.post(
        "/api/visits/check-duplicate",
        json={
            "beneficiary_name": "Sita",
            "visit_date": today_str,
            "visit_category": "maternal_health",
        },
    )
    assert dup_check.status_code == 200
    assert dup_check.json()["has_duplicate"] is True
    assert len(dup_check.json()["matching_visits"]) >= 1

    # Saving duplicate without allow_duplicate=True returns 409 without overwriting
    blocked = client.post(
        "/api/visits",
        json={
            "beneficiary_name": "Sita",
            "visit_date": today_str,
            "visit_category": "maternal_health",
            "notes": "Second check today",
            "confirmed": True,
        },
    )
    assert blocked.status_code == 409
    assert blocked.json()["duplicate_detected"] is True

    # With allow_duplicate=True it saves both
    allowed = client.post(
        "/api/visits",
        json={
            "beneficiary_name": "Sita",
            "visit_date": today_str,
            "visit_category": "maternal_health",
            "notes": "Confirmed second visit",
            "confirmed": True,
            "allow_duplicate": True,
        },
    )
    assert allowed.status_code == 201
    new_visit_id = allowed.json()["visit"]["id"]

    # Update visit requires confirmation
    unconf_upd = client.patch(
        f"/api/visits/{new_visit_id}",
        json={"confirmed": False, "notes": "Updated note"},
    )
    assert unconf_upd.status_code == 400

    conf_upd = client.patch(
        f"/api/visits/{new_visit_id}",
        json={"confirmed": True, "notes": "Updated confirmed note"},
    )
    assert conf_upd.status_code == 200
    assert conf_upd.json()["notes"] == "Updated confirmed note"

    # Daily briefing & weekly report pull real SQLite counts
    briefing = client.get("/api/dashboard/briefing?language=en-IN")
    assert briefing.status_code == 200
    assert briefing.json()["pending_followups_count"] >= 3
    assert "pending follow-up" in briefing.json()["spoken_briefing"]

    report = client.get("/api/reports/summary?period=weekly")
    assert report.status_code == 200
    assert report.json()["total_visits"] >= 4
    assert "maternal health" in report.json()["narrative_summary"]

    # Voice tomorrow + report + voice complete followup
    tmrw = client.post(
        "/api/voice/parse",
        json={"transcript": "Who needs a follow-up tomorrow?", "language": "en-IN"},
    )
    assert tmrw.status_code == 200
    assert tmrw.json()["query_result"]["type"] == "followups_week"

    v_rep = client.post(
        "/api/voice/parse",
        json={"transcript": "Generate my weekly report.", "language": "en-IN"},
    )
    assert v_rep.status_code == 200
    assert v_rep.json()["query_result"]["type"] == "work_report"






