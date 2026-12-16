import pytest, json, httpx
from fastapi.testclient import TestClient
from app import app, root
from tools_server import field_gaps, review_counts
from engine import parse, issues
from unittest.mock import patch

client = TestClient(app, headers={"X-Ledger": "review"})


@pytest.fixture(autouse=True)
def setup(tmp_path, monkeypatch):
    monkeypatch.setenv("LEDGER_DB", str(tmp_path / "test.db"))
    for key in ["GRAPH_TOKEN", "GRAPH_DRIVE_ID", "GEMINI_API_KEY", "GEMINI_MODEL"]:
        monkeypatch.setenv(key, "test")
    monkeypatch.setenv("FLOW_URL", "https://example.invalid")


def upload(name="a.txt", raw=None, ai=False):
    return client.post(
        "/api/docs",
        params={"ai": ai},
        files={
            "file": (
                name,
                (
                    raw
                    if raw is not None
                    else (root / "samples/01-SUB-081.txt").read_bytes()
                ),
            )
        },
    )


def review(d, decision="Approved", note=""):
    return client.post(
        f"/api/docs/{d['id']}/review",
        json=dict(
            fields=d["fields"],
            actor="Eric",
            version=d["version"],
            decision=decision,
            note=note,
        ),
    )


def test_demo():
    for _ in range(2):
        assert client.post("/api/demo").is_success
    assert review_counts()["Pending"] == 6 and len(field_gaps()) == 2


def test_duplicate():
    assert upload().is_success and upload().status_code == 409


@pytest.mark.parametrize(
    "name,raw",
    [
        ("a.exe", b"abc"),
        ("a.txt", b""),
        ("a.txt", b"x" * 2000001),
        ("a.pdf", b"bad"),
        ("a.txt", b"\xff"),
    ],
)
def test_invalid(name, raw):
    assert upload(name, raw).status_code == 422


def test_dates():
    assert "due" in issues({"due": "2027-02-29"})


def test_conflict():
    assert parse("Owner: A\nOwner: B")["owner"] == ""


def test_review():
    d = upload().json()
    assert review(d).is_success and review(d).status_code == 409


def test_incomplete():
    d = upload(raw=b"Project: West").json()
    assert review(d).status_code == 422 and review(d, "Rejected").status_code == 422
    assert review(d, "Rejected", "No details").is_success
    assert client.post("/api/docs/1/publish").status_code == 409


def test_gate():
    upload()
    assert client.post("/api/docs/1/publish").status_code == 409


def test_retry():
    review(upload().json())
    url = "/api/docs/1/publish"
    # Mock individual module binding to leave the ASGI TestClient intact.
    ok = httpx.Response(200, request=httpx.Request("PUT", "https://example.invalid"))
    with patch("engine.httpx") as h:
        h.put.return_value = ok
        h.post.side_effect = [RuntimeError("secret"), ok]
        r = client.post(url)
        assert r.status_code == 502 and "secret" not in r.text
        assert client.post(url).json()["stage"] == "done"
        client.post(url)
        assert h.put.call_count == 2 and h.post.call_count == 2


def test_gemini():
    with patch("engine.httpx") as h:
        fields = parse("Project: Lake")
        h.post.return_value.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": json.dumps(fields)}]}}]
        }
        d = upload(ai=True).json()
        assert d["fields"] == fields and d["status"] == "Pending"


def test_header():
    assert TestClient(app).post("/api/demo").status_code == 403


def test_pdf():
    d = upload("West-Pier.pdf", (root / "samples/West-Pier.pdf").read_bytes()).json()
    assert d["fields"]["reference"] == "SUB-218" and not d["flags"]
