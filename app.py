import hashlib, os, sqlite3, json, time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, HTTPException, UploadFile, Request
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import engine

root = Path(__file__).parent
app = FastAPI(title="SiteLedger", version="1.0")


@contextmanager
def db():
    c = sqlite3.connect(os.getenv("LEDGER_DB", str(root / "ledger.sqlite")), timeout=65)
    c.row_factory = sqlite3.Row
    try:
        with c:
            c.execute(
                "CREATE TABLE IF NOT EXISTS docs(id INTEGER PRIMARY KEY,digest TEXT UNIQUE,data TEXT,raw BLOB)"
            )
            yield c
    finally:
        c.close()


@app.middleware("http")
async def local(request: Request, call_next):
    if request.method != "GET" and request.headers.get("x-ledger") != "review":
        return JSONResponse({"detail": "Missing review header"}, 403)
    r = await call_next(request)
    r.headers["X-Content-Type-Options"] = "nosniff"
    r.headers["X-Frame-Options"] = "DENY"
    r.headers["Cache-Control"] = "no-store"
    return r


def log(d, event, actor="System"):
    d["events"].append(
        dict(
            time=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            event=event,
            actor=actor,
        )
    )
    d["version"] = len(d["events"])


def save(c, d):
    c.execute("UPDATE docs SET data=? WHERE id=?", (json.dumps(d), d["id"]))


def get(c, i):
    row = c.execute("SELECT * FROM docs WHERE id=?", (i,)).fetchone()
    if not row:
        raise HTTPException(404, "Unknown document")
    return json.loads(row["data"]), row["raw"]


def add(c, name, raw, ai=False):
    ext = name.split(".")[-1].lower()
    if ext not in ("txt", "pdf") or len(raw) > 2000000:
        raise HTTPException(422, "Use TXT or PDF up to 2 MB.")
    digest = hashlib.sha256(raw).hexdigest()
    if c.execute("SELECT id FROM docs WHERE digest=?", (digest,)).fetchone():
        raise HTTPException(409, "This file is already in the register.")
    try:
        text = engine.read_text(raw, ext)
        if not text or len(text) > 30000 or "\x00" in text:
            raise ValueError()
    except Exception:
        raise HTTPException(
            422,
            "Use readable UTF-8 or a text PDF up to 10 pages and 30,000 characters.",
        )
    start = time.perf_counter()
    try:
        fields = engine.gemini(text) if ai else engine.parse(text)
    except Exception:
        raise HTTPException(
            502, "Gemini unavailable. Check configuration or retry locally."
        )
    d = dict(
        name=name,
        ext=ext,
        digest=digest,
        text=text,
        original=fields,
        fields=fields,
        status="Pending",
        events=[],
        stage="file",
        method="Gemini" if ai else "Local",
        milliseconds=round((time.perf_counter() - start) * 1000, 3),
        flags=engine.issues(fields),
    )
    log(d, "Extracted • " + d["method"])
    try:
        d["id"] = c.execute(
            "INSERT INTO docs(digest,raw) VALUES(?,?)", (digest, raw)
        ).lastrowid
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Duplicate document")
    save(c, d)
    return d


@app.get("/api/docs")
def register():
    with db() as c:
        return dict(
            docs=[
                json.loads(r[0])
                for r in c.execute("SELECT data FROM docs ORDER BY id DESC")
            ],
            ai=bool(os.getenv("GEMINI_API_KEY") and os.getenv("GEMINI_MODEL")),
            graph=bool(os.getenv("GRAPH_TOKEN") and os.getenv("GRAPH_DRIVE_ID")),
            flow=bool(os.getenv("FLOW_URL")),
        )


@app.post("/api/demo")
def demo():
    with db() as c:
        for f in sorted((root / "samples").glob("*.txt")):
            try:
                add(c, f.name, f.read_bytes())
            except HTTPException as e:
                if e.status_code != 409:
                    raise
    return {"ok": True}


@app.post("/api/docs")
def upload(file: UploadFile, ai: bool = False):
    with db() as c:
        return add(c, file.filename or "", file.file.read(2000001), ai)


class Review(BaseModel):
    version: int
    actor: str = Field(max_length=80)
    fields: dict[str, str]
    decision: str
    note: str = Field(default="", max_length=500)


@app.post("/api/docs/{i}/review")
def review(i: int, r: Review):
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        d, _ = get(c, i)
        if d["version"] != r.version or d["status"] != "Pending":
            raise HTTPException(409, "Record changed. Refresh before reviewing.")
        if (
            not r.actor.strip()
            or r.decision not in ("Approved", "Rejected")
            or set(r.fields) != set(engine.keys)
        ):
            raise HTTPException(422, "Enter a reviewer and a valid decision.")
        fields = {k: v.strip() for k, v in r.fields.items()}
        flags = engine.issues(fields)
        if flags and r.decision == "Approved":
            raise HTTPException(422, "Check required fields: " + ", ".join(flags))
        if r.decision == "Rejected" and not r.note.strip():
            raise HTTPException(422, "Add a reason for rejection.")
        d.update(fields=fields, status=r.decision, flags=flags, note=r.note.strip())
        log(d, r.decision, r.actor.strip())
        save(c, d)
        return d


@app.post("/api/docs/{i}/publish")
def publish(i: int):
    for step in range(3):
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            d, raw = get(c, i)
            if d["status"] != "Approved":
                raise HTTPException(409, "Approval required")
            stage = d["stage"]
            if stage == "done":
                return d
            try:
                engine.deliver(stage, d, raw)
            except Exception:
                log(d, "Failed • " + stage)
                save(c, d)
                return JSONResponse(
                    {
                        "detail": "Delivery failed at "
                        + stage
                        + ". Check credentials and retry."
                    },
                    502,
                )
            log(d, "Accepted • " + stage)
            d["stage"] = {
                "file": "metadata",
                "metadata": "flow" if os.getenv("FLOW_URL") else "done",
                "flow": "done",
            }[stage]
            save(c, d)
    return d


app.mount("/", StaticFiles(directory=root / "web", html=True), name="web")
