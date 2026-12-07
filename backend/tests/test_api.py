from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)
ODE = [["E4", "E4", "F4", "G4"], ["G4", "F4", "E4", "D4"], ["C4", "C4", "D4", "E4"], ["E4", "D4", "D4", "D4"]]


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


def test_knowledge_and_examples():
    k = client.get("/api/knowledge").json()
    assert len(k["chords"]) == 7 and k["beat_weights"]["1"] > k["beat_weights"]["2"]
    ex = client.get("/api/examples").json()
    assert ex[0]["id"] == "ode_to_joy"


def test_harmonize_ode():
    r = client.post("/api/harmonize", json={"measures": ODE})
    assert r.status_code == 200
    d = r.json()
    assert [c["name"] for c in d["chords"]] == ["C", "G", "C", "G"]
    assert len(d["explanations"]) == 4
    first = d["explanations"][0]
    assert first["beats"][2]["role"] == "passing tone"  # F between E and G
    assert first["summary"].startswith("Measure 1: C (I")
    assert d["stats"]["boolean_variables"] == 28
    assert sum(t["weight"] for t in d["trace"] if t["satisfied"]) == d["total_score"]


def test_harmonize_rejects_bad_input():
    r = client.post("/api/harmonize", json={"measures": [["C#4"] * 4] * 4})
    assert r.status_code == 422
    assert "not in C major" in r.json()["detail"]
