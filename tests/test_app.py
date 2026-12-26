"""Automated verification tests matching Slide 10 simulation parameters & API contracts."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_and_languages() -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["kb_documents"] >= 7
    assert body["glossary_terms"] >= 10
    assert body["procedure_guides"] >= 4
    assert body["legal_aid_services"] >= 8
    assert body["laws_count"] >= 25

    langs = client.get("/api/languages")
    assert langs.status_code == 200
    codes = {item["code"] for item in langs.json()["languages"]}
    assert {
        "en", "hi", "mr", "ta", "te", "bn",
        "gu", "kn", "ml", "pa", "ur", "ne",
    }.issubset(codes)


def test_slide_10_simulation_queries_accuracy() -> None:
    """Verify the exact sample questions listed in Slide 10 retrieve accurate verified topics."""
    cases = [
        ("What is free legal aid?", "free-legal-aid"),
        ("How can I find a legal services authority?", "find-legal-authority"),
        ("What are my basic consumer rights?", "consumer-rights"),
        ("Where can I find information about filing a complaint?", "filing-complaint-fir"),
    ]
    for question, expected_topic_id in cases:
        resp = client.post("/api/ask", json={"question": question, "lang": "en"})
        assert resp.status_code == 200
        data = resp.json()
        assert data["topic_id"] == expected_topic_id
        assert data["low_confidence"] is False
        assert data["source"]["url"].startswith("https://")
        assert len(data["action_steps"]) >= 3
        assert "not a substitute for advice from a qualified lawyer" in data["disclaimer"].lower()


def test_hindi_and_marathi_queries() -> None:
    hi_resp = client.post(
        "/api/ask",
        json={"question": "मुफ्त कानूनी सहायता क्या है?", "lang": "hi"},
    )
    assert hi_resp.status_code == 200
    assert hi_resp.json()["topic_id"] == "free-legal-aid"
    assert hi_resp.json()["lang"] == "hi"
    assert "15100" in hi_resp.json()["simple_explanation"] or "15100" in " ".join(
        hi_resp.json()["action_steps"]
    )

    mr_resp = client.post(
        "/api/ask",
        json={"question": "पोलिस तक्रार किंवा FIR कशी दाखल करावी?", "lang": "mr"},
    )
    assert mr_resp.status_code == 200
    assert mr_resp.json()["topic_id"] == "filing-complaint-fir"
    assert mr_resp.json()["lang"] == "mr"


def test_transliterated_hinglish_query() -> None:
    resp = client.post(
        "/api/ask",
        json={"question": "muft vakeel kaise milega", "lang": "hi"},
    )
    assert resp.status_code == 200
    assert resp.json()["topic_id"] == "free-legal-aid"


def test_jargon_simplifier_and_glossary() -> None:
    simplify = client.post(
        "/api/simplify",
        json={
            "text": "The police registered an FIR and the accused applied for bail with a Vakalatnama.",
            "lang": "en",
        },
    )
    assert simplify.status_code == 200
    matched_ids = {t["id"] for t in simplify.json()["matched_terms"]}
    assert {"fir", "bail", "vakalatnama"}.issubset(matched_ids)

    glossary = client.get("/api/glossary?lang=mr&q=lok")
    assert glossary.status_code == 200
    assert any(term["id"] == "lok-adalat" for term in glossary.json()["terms"])


def test_procedures_and_official_legal_aid_directory() -> None:
    procs = client.get("/api/procedures?lang=en")
    assert procs.status_code == 200
    proc_ids = {p["id"] for p in procs.json()["procedures"]}
    assert {
        "apply-free-legal-aid",
        "file-police-complaint",
        "file-consumer-complaint",
        "file-rti-application",
    }.issubset(proc_ids)

    aid = client.get("/api/legal-aid?lang=en")
    assert aid.status_code == 200
    aid_ids = {s["id"] for s in aid.json()["services"]}
    assert {"nalsa", "tele-law", "ecourts", "umang", "pune-dlsa"}.issubset(aid_ids)


def test_homepage_and_tts_endpoint(monkeypatch) -> None:
    home = client.get("/")
    assert home.status_code == 200
    assert "Legal Mitra" in home.text
    assert 'rel="manifest"' in home.text
    assert "gate-logo" in home.text
    assert "header-logo" in home.text

    monkeypatch.setattr("app.main.synthesize_speech_mp3", lambda text, lang: b"ID3MOCKMP3")
    tts = client.post("/api/tts", json={"text": "Hello citizen", "lang": "en"})
    assert tts.status_code == 200
    assert tts.headers["content-type"].startswith("audio/mpeg")
    assert tts.content == b"ID3MOCKMP3"


def test_pwa_manifest_service_worker_and_offline_bundle() -> None:
    manifest = client.get("/manifest.webmanifest")
    assert manifest.status_code == 200
    assert manifest.json()["display"] == "standalone"
    assert manifest.json()["short_name"] == "Legal Mitra"

    sw = client.get("/sw.js")
    assert sw.status_code == 200
    assert "legal-mitra-pwa" in sw.text

    icon192 = client.get("/static/icons/icon-192.png")
    assert icon192.status_code == 200
    assert icon192.content.startswith(b"\x89PNG")

    bundle = client.get("/api/offline-bundle")
    assert bundle.status_code == 200
    body = bundle.json()
    assert len(body["kb_docs"]) >= 7
    assert len(body["glossary"]) >= 10
    assert len(body["procedures"]) >= 4
    assert len(body["directory"]) >= 8
    assert len(body["laws"]) >= 25

    net = client.get("/api/network-info")
    assert net.status_code == 200
    assert ":8000" in net.json()["lan_url"]

    cloud_net = client.get(
        "/api/network-info",
        headers={"host": "legal-mitra.onrender.com", "x-forwarded-proto": "https"},
    )
    assert cloud_net.status_code == 200
    assert cloud_net.json()["lan_url"] == "https://legal-mitra.onrender.com"


def test_all_laws_alphabetical_and_search() -> None:
    all_laws = client.get("/api/laws?lang=en")
    assert all_laws.status_code == 200
    laws = all_laws.json()["laws"]
    assert len(laws) >= 25
    names = [law["name"].lower() for law in laws]
    assert names == sorted(names)

    search_res = client.get("/api/laws?lang=en&q=consumer")
    assert search_res.status_code == 200
    assert any(law["id"] == "consumer-protection-act" for law in search_res.json()["laws"])

    letter_res = client.get("/api/laws?lang=mr&letter=R")
    assert letter_res.status_code == 200
    assert len(letter_res.json()["laws"]) >= 3
    assert all(law["letter"] == "R" for law in letter_res.json()["laws"])
