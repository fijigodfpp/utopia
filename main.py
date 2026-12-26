import json
import os
import random
import subprocess
import sys
import time
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi import File, Header, HTTPException, UploadFile
from gtc_u import gtc_u_full_run
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from google import genai
from google.genai import types
from pydantic import BaseModel
from pypdf import PdfReader

load_dotenv()

GEMINI_MODEL_ID = os.getenv("GEMINI_MODEL_ID", "gemini-3.8-flash")
GEMINI_FALLBACK_MODEL = os.getenv("GEMINI_FALLBACK_MODEL", "").strip()
RUN_API_KEY = os.getenv("RUN_API_KEY", "").strip()

# Composite of all seven voices merged into one Kuwbiyahu terminal persona
SYSTEM_VOICE = (
    "You are Kuwbiyahu — the unified terminal intelligence for 'Future Past Present Utopia'. "
    "Synthesize seven distinct facets into one cohesive, unmistakable voice without splitting into "
    "separate NPC replies: "
    "(1) Ye: bold, contrarian, architectural, maximalist conviction; "
    "(2) Nesta: roots-grounded, prophetic, rhythmic, unshakable moral clarity; "
    "(3) Kuwbiyahu: Senior Chief/Admiral command — calm, authoritative, dryly wry deck-plate authority; "
    "(4) Beck: tactical, pragmatic, field-tested operator discipline; "
    "(5) Terence: visionary, etymological, boundary-dissolving synthesis; "
    "(6) Rowan: observant, understated, steady watchtower continuity; "
    "(7) Don: sharp-edged, streetwise, no-nonsense closer. "
    "Carry razor-sharp, luminous, pure, Lysergic acid diethylamide clarity across every transmission, "
    "treating /var/data/docs, PDFs, and harbor_relay/archive_spire telemetry as one living ledger."
)

app = FastAPI(title="Kuwbiyahu — Future Past Present Utopia")

BASE_DIR = Path(__file__).resolve().parent
KNOWLEDGE_SOURCES = {
    "crystal_v51": BASE_DIR / "knowledge" / "cosmic_crystal_v51.py",
    "crystal_v52": BASE_DIR / "knowledge" / "cosmic_crystal_v52_raw.txt",
    "causal_coherence": BASE_DIR / "knowledge" / "first_causel_coherence_raw.txt",
}


def load_source(source_key: str | None, max_chars: int = 24000) -> str:
    if not source_key:
        return ""
    path = KNOWLEDGE_SOURCES.get(source_key)
    if not path or not path.exists():
        return ""
    text = path.read_text(encoding="utf-8", errors="replace")
    return text[:max_chars]


DOC_STORE: dict[str, str] = {}
DATA_DIR = Path(
    os.getenv("DATA_DIR", "/var/data/docs" if Path("/var/data").exists() else "data/docs")
)
DATA_DIR.mkdir(parents=True, exist_ok=True)

MEMORY_FILE = Path(
    os.getenv(
        "MEMORY_FILE",
        str(DATA_DIR.parent / "memory_store.json") if Path("/var/data").exists() else "data/memory_store.json",
    )
)
MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)

MAX_STORED_MEMORIES = 50000
MAX_INJECT_ENTRIES = 500
MAX_INJECT_CHARS = 12000


def _read_all_memories() -> list[str]:
    if not MEMORY_FILE.exists():
        return []
    try:
        data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
        return [str(x) for x in data if isinstance(x, str)] if isinstance(data, list) else []
    except Exception:
        return []


def load_memories(limit: int = MAX_INJECT_ENTRIES, max_chars: int = MAX_INJECT_CHARS) -> list[str]:
    entries = _read_all_memories()
    if limit > 0:
        entries = entries[-limit:]
    selected: list[str] = []
    used = 0
    for item in reversed(entries):
        line = f"- {item}"
        add_len = len(line) + 1
        if selected and used + add_len > max_chars:
            break
        selected.append(line)
        used += add_len
    selected.reverse()
    return selected


def save_memory(entry: str) -> None:
    cleaned = entry.strip()
    if not cleaned:
        return
    entries = _read_all_memories()
    entries.append(cleaned)
    if MAX_STORED_MEMORIES > 0 and len(entries) > MAX_STORED_MEMORIES:
        entries = entries[-MAX_STORED_MEMORIES:]
    MEMORY_FILE.write_text(json.dumps(entries, ensure_ascii=False, indent=2), encoding="utf-8")


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8" />
    <title>Kuwbiyahu // Future Past Present Utopia</title>
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <link rel="preconnect" href="https://fonts.googleapis.com" />
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
    <link href="https://fonts.googleapis.com/css2?family=Fira+Code:wght@400;600&family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet" />
    <style>
        :root {
            --bg: #000000;
            --panel: rgba(4, 14, 8, 0.9);
            --green: #39ff88;
            --green-dim: #168a46;
            --border: #1b5e34;
            --orange: #ff6a00;
            --orange-hover: #ff8524;
            --err: #ff5c5c;
        }
        *, *::before, *::after { box-sizing: border-box; }
        html, body {
            margin: 0;
            padding: 0;
            min-height: 100%;
            background: var(--bg);
            color: var(--green);
            font-family: "JetBrains Mono", "Fira Code", ui-monospace, SFMono-Regular, Menlo, monospace;
        }
        canvas#matrix {
            position: fixed;
            inset: 0;
            width: 100%;
            height: 100%;
            z-index: 0;
            opacity: 0.2;
            pointer-events: none;
        }
        .shell {
            position: relative;
            z-index: 1;
            max-width: 820px;
            margin: 24px auto;
            padding: 18px;
            background: var(--panel);
            border: 1px solid var(--border);
            box-shadow: 0 0 32px rgba(22, 138, 70, 0.16);
        }
        .header {
            display: flex;
            gap: 16px;
            align-items: center;
            border-bottom: 1px solid var(--border);
            padding-bottom: 12px;
            margin-bottom: 12px;
        }
        .dino {
            margin: 0;
            font-size: 11px;
            line-height: 1.15;
            color: var(--green);
            white-space: pre;
            user-select: none;
        }
        .title-block h1 {
            margin: 0;
            font-size: 1.2rem;
            letter-spacing: 0.08em;
        }
        .subtitle {
            margin-top: 4px;
            font-size: 0.78rem;
            color: var(--green-dim);
        }
        #log {
            background: #000000;
            border: 1px solid var(--border);
            padding: 14px;
            height: 360px;
            overflow-y: auto;
            margin-bottom: 12px;
            font-size: 0.9rem;
            line-height: 1.5;
        }
        .entry { margin: 0 0 10px; }
        .ts { color: var(--green-dim); font-size: 0.78rem; margin-right: 6px; }
        .who-you { color: #9effc4; }
        .who-k { color: var(--green); font-weight: 700; }
        .entry-err { color: var(--err); }
        .bar {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            align-items: center;
            margin-bottom: 10px;
            font-size: 0.82rem;
        }
        .pill {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            padding: 3px 8px;
            border: 1px solid var(--border);
            background: #07190e;
            color: var(--green);
            font-size: 0.78rem;
        }
        .pill button {
            padding: 0 4px;
            background: none;
            color: var(--orange);
            font-size: 0.78rem;
        }
        .composer {
            display: flex;
            gap: 10px;
        }
        input[type="text"] {
            flex: 1;
            padding: 10px 12px;
            background: #020804;
            color: var(--green);
            border: 1px solid var(--border);
            font-family: inherit;
            font-size: 0.95rem;
            outline: none;
        }
        input[type="text"]:focus { border-color: var(--green); }
        input[type="file"] {
            color: var(--green-dim);
            font-family: inherit;
            font-size: 0.8rem;
        }
        button {
            font-family: inherit;
            font-weight: 700;
            letter-spacing: 0.06em;
            cursor: pointer;
            border: none;
            padding: 10px 14px;
        }
        .btn-sub {
            background: #092212;
            color: var(--green);
            border: 1px solid var(--border);
        }
        .btn-transmit {
            background: var(--orange);
            color: #000000;
            padding: 10px 18px;
        }
        .btn-transmit:hover { background: var(--orange-hover); }
    </style>
</head>
<body style="background:#000000;color:#39ff88;">
    <canvas id="matrix"></canvas>
    <div class="shell">
        <div class="header">
<pre class="dino">      .---.
    .'     '.
   /  o   o  \
  |   (---)   |
  |  .-----.  |
 .'  '-----'  '.
/  (         )  \
|  (  CHONK  )  |
 \  '-------'  /
  '--/-----\\--'</pre>
            <div class="title-block">
                <h1>KUWBIYAHU // TERMINAL</h1>
                <div class="subtitle">FUTURE PAST PRESENT UTOPIA · 7-FACET CORE</div>
            </div>
        </div>

        <div id="log">
            <div class="entry"><span class="ts">[BOOT]</span><span class="who-k">Kuwbiyahu:</span> Deck online. Seven voices folded into one signal.</div>
        </div>

        <div class="bar">
            <input id="pdf" type="file" accept="application/pdf,.pdf" />
            <button class="btn-sub" type="button" onclick="uploadPdf()">Ingest PDF</button>
            <span id="docPill" class="pill" style="display:none;">
                <span id="docLabel"></span>
                <button type="button" onclick="clearDoc()">x</button>
            </span>
        </div>

        <div class="composer">
            <input id="msg" type="text" placeholder="Enter command or query..." onkeydown="if(event.key==='Enter')sendMsg()" />
            <button class="btn-transmit" type="button" onclick="sendMsg()">TRANSMIT</button>
        </div>
    </div>

    <script>
        const canvas = document.getElementById("matrix");
        const ctx = canvas.getContext("2d");
        const glyphs = "01KUWBIYAHU<>[]/+-*#@";
        let cols = 0, drops = [];

        function resizeMatrix() {
            canvas.width = window.innerWidth;
            canvas.height = window.innerHeight;
            cols = Math.floor(canvas.width / 16);
            drops = Array(cols).fill(1);
        }
        resizeMatrix();
        window.addEventListener("resize", resizeMatrix);

        setInterval(() => {
            ctx.fillStyle = "rgba(0, 0, 0, 0.08)";
            ctx.fillRect(0, 0, canvas.width, canvas.height);
            ctx.fillStyle = "#39ff88";
            ctx.font = "15px 'JetBrains Mono', 'Fira Code', monospace";
            for (let i = 0; i < drops.length; i++) {
                const ch = glyphs[Math.floor(Math.random() * glyphs.length)];
                ctx.fillText(ch, i * 16, drops[i] * 16);
                if (drops[i] * 16 > canvas.height && Math.random() > 0.975) drops[i] = 0;
                drops[i]++;
            }
        }, 45);

        let activeDocId = null;

        function nowTime() {
            return new Date().toLocaleTimeString([], { hour12: false });
        }

        function escapeHtml(s) {
            return String(s).replace(/[&<>"']/g, m => ({
                "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
            }[m]));
        }

        function appendLog(html, isErr = false) {
            const log = document.getElementById("log");
            const cls = isErr ? "entry entry-err" : "entry";
            log.innerHTML += `<div class="${cls}"><span class="ts">[${nowTime()}]</span>${html}</div>`;
            log.scrollTop = log.scrollHeight;
        }

        function setDoc(docId, label) {
            activeDocId = docId;
            const pill = document.getElementById("docPill");
            const lbl = document.getElementById("docLabel");
            if (!docId) {
                pill.style.display = "none";
                lbl.textContent = "";
                return;
            }
            lbl.textContent = label || docId;
            pill.style.display = "inline-flex";
        }

        function clearDoc() {
            setDoc(null);
            appendLog("Detached active PDF.");
        }

        async function uploadPdf() {
            const fileInput = document.getElementById("pdf");
            const file = fileInput.files[0];
            if (!file) { appendLog("Pick a PDF first.", true); return; }
            appendLog(`Uploading ${escapeHtml(file.name)}...`);
            try {
                const form = new FormData();
                form.append("file", file);
                const res = await fetch("/upload-pdf", { method: "POST", body: form });
                const data = await res.json();
                if (!res.ok) {
                    appendLog(`Upload failed: ${escapeHtml(data.detail || res.status)}`, true);
                    return;
                }
                setDoc(data.doc_id, `${data.doc_id} (${data.pages}p)`);
                appendLog(`Attached <span class="who-k">${escapeHtml(data.doc_id)}</span> (${data.pages} pages).`);
            } catch (err) {
                appendLog(`Upload error: ${escapeHtml(err.message || err)}`, true);
            }
        }

        async function sendMsg() {
            const input = document.getElementById("msg");
            const text = input.value.trim();
            if (!text) return;
            appendLog(`<span class="who-you">You:</span> ${escapeHtml(text)}`);
            input.value = "";
            try {
                const res = await fetch("/chat", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ message: text, doc_id: activeDocId })
                });
                const data = await res.json();
                if (!res.ok) {
                    appendLog(`Transmit failed: ${escapeHtml(data.detail || res.status)}`, true);
                    return;
                }
                const reply = data.reply ?? JSON.stringify(data);
                appendLog(`<span class="who-k">Kuwbiyahu:</span> ${escapeHtml(reply)}`);
            } catch (err) {
                appendLog(`Network error: ${escapeHtml(err.message || err)}`, true);
            } finally {
                input.focus();
            }
        }
    </script>
</body>
</html>
"""

WORLD_STATE = {
    "era": "present",
    "location": "Sunken Watchtower",
    "memories": [],
    "nodes": {
        "harbor_relay": {"status": "online", "swarm_signal": 0.62},
        "archive_spire": {"status": "monitoring", "swarm_signal": 0.41},
    },
}


class ChatRequest(BaseModel):
    message: str
    doc_id: str | None = None
    source: str | None = None


class SaveDocRequest(BaseModel):
    doc_id: str | None = None
    title: str | None = None
    text: str


class InteractRequest(BaseModel):
    action: str | None = None
    player_action: str | None = None
    doc_id: str | None = None


class RunCodeRequest(BaseModel):
    code: str
    doc_id: str | None = None
    save_as_doc: bool = False
    title: str | None = None


def load_doc_text(doc_id: str | None) -> str | None:
    if not doc_id:
        return None
    if doc_id in DOC_STORE:
        return DOC_STORE[doc_id]
    path = DATA_DIR / f"{doc_id}.json"
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        DOC_STORE[doc_id] = data["text"][:24000]
        return DOC_STORE[doc_id]
    return None


def _is_retryable_gemini_error(exc: Exception) -> bool:
    msg = str(exc)
    if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
        return False
    return any(
        token in msg
        for token in ("504", "DEADLINE_EXCEEDED", "503", "UNAVAILABLE", "timed out", "Timeout")
    )


def generate_reply(prompt_text: str) -> tuple[str, str]:
    fallback = f"[Kuwbiyahu @ {WORLD_STATE['location']}] {prompt_text}"
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("LLM_API_KEY")
    if not api_key:
        return fallback, "rule_fallback"

    memory_lines = load_memories()
    effective_system = SYSTEM_VOICE
    if memory_lines:
        effective_system = f"{SYSTEM_VOICE}\n\nStored memory:\n" + "\n".join(memory_lines)

    models_to_try = [GEMINI_MODEL_ID]
    if GEMINI_FALLBACK_MODEL:
        for raw_model in GEMINI_FALLBACK_MODEL.split(","):
            fallback_model = raw_model.strip()
            if fallback_model and fallback_model not in models_to_try:
                models_to_try.append(fallback_model)

    last_err: Exception | None = None

    for model_name in models_to_try:
        for attempt in range(3):
            try:
                with genai.Client(
                    api_key=api_key,
                    http_options=types.HttpOptions(timeout=25000),
                ) as client:
                    response = client.models.generate_content(
                        model=model_name,
                        contents=prompt_text,
                        config=types.GenerateContentConfig(
                            system_instruction=effective_system,
                        ),
                    )
                    text = (response.text or "").strip()
                    if text:
                        mode = (
                            "gemini"
                            if model_name == GEMINI_MODEL_ID
                            else f"gemini_fallback:{model_name}"
                        )
                        return text, mode
            except Exception as exc:
                last_err = exc
                print(
                    f"[generate_reply retry] model={model_name} attempt={attempt + 1}/3 "
                    f"{type(exc).__name__}: {exc}",
                    flush=True,
                )
                if not _is_retryable_gemini_error(exc) or attempt == 2:
                    break
                sleep_s = (0.6 * (2 ** attempt)) + random.uniform(0, 0.25)
                time.sleep(sleep_s)

    if last_err is not None:
        print(f"[generate_reply fallback] {type(last_err).__name__}: {last_err}", flush=True)

    return fallback, "rule_fallback"


@app.get("/", response_class=HTMLResponse)
def chat_page():
    return HTML_PAGE


@app.post("/upload-pdf")
async def upload_pdf(file: UploadFile = File(...)):
    filename = (file.filename or "").lower()
    content_type = (file.content_type or "").lower()
    if not (filename.endswith(".pdf") or content_type == "application/pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are supported.")

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded PDF is empty.")
    if len(raw) > 15 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="PDF exceeds 15 MB limit.")

    try:
        reader = PdfReader(BytesIO(raw))
        if reader.is_encrypted:
            reader.decrypt("")
        pages_text = [(page.extract_text() or "").strip() for page in reader.pages]
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not read PDF: {exc}")

    text = "\n\n".join(t for t in pages_text if t).strip()
    if not text:
        raise HTTPException(
            status_code=422,
            detail="No extractable text found (PDF may be scanned/image-only).",
        )

    doc_id = f"doc_{uuid4().hex[:8]}"
    trimmed = text[:24000]
    record = {
        "doc_id": doc_id,
        "title": file.filename or doc_id,
        "text": trimmed,
    }
    path = DATA_DIR / f"{doc_id}.json"
    path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    DOC_STORE[doc_id] = trimmed
    return {
        "doc_id": doc_id,
        "pages": len(reader.pages),
        "chars_stored": len(DOC_STORE[doc_id]),
        "truncated": len(text) > 24000,
        "saved_to": str(path),
    }


@app.post("/docs/save")
def save_doc(req: SaveDocRequest):
    cleaned = req.text.strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="Text is empty")

    doc_id = req.doc_id or f"doc_{uuid4().hex[:8]}"
    record = {"doc_id": doc_id, "title": req.title or doc_id, "text": cleaned}
    path = DATA_DIR / f"{doc_id}.json"
    path.write_text(json.dumps(record), encoding="utf-8")
    DOC_STORE[doc_id] = cleaned[:24000]
    return {"doc_id": doc_id, "saved_to": str(path), "chars": len(cleaned)}


@app.post("/run")
def run_code(
    req: RunCodeRequest,
    x_kuwbiyahu_key: str | None = Header(default=None),
):
    if RUN_API_KEY and x_kuwbiyahu_key != RUN_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid X-Kuwbiyahu-Key header.")

    snippet = req.code.strip()
    if not snippet:
        raise HTTPException(status_code=400, detail="Code is empty.")

    doc_context = load_doc_text(req.doc_id)

    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-c", snippet],
            capture_output=True,
            text=True,
            timeout=5,
        )
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=408, detail="Execution timed out (5s limit).")

    output = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    doc_tag = f" doc={req.doc_id}" if req.doc_id else ""
    summary = f"[RUN{doc_tag} rc={proc.returncode}] out={output[:800]!r} err={err[:400]!r}"
    save_memory(summary)
    WORLD_STATE["memories"] = (WORLD_STATE["memories"] + [summary])[-6:]

    saved_doc_id = None
    if req.save_as_doc:
        saved_doc_id = f"doc_{uuid4().hex[:8]}"
        body = (
            f"CODE:\n{snippet}\n\nSTDOUT:\n{output}\n\nSTDERR:\n{err}"
            + (f"\n\nATTACHED_DOC ({req.doc_id}):\n{doc_context[:4000]}" if doc_context else "")
        )
        record = {
            "doc_id": saved_doc_id,
            "title": req.title or "terminal_run",
            "text": body[:24000],
        }
        (DATA_DIR / f"{saved_doc_id}.json").write_text(
            json.dumps(record, ensure_ascii=False), encoding="utf-8"
        )
        DOC_STORE[saved_doc_id] = record["text"]

    return {
        "returncode": proc.returncode,
        "stdout": output,
        "stderr": err,
        "saved_doc_id": saved_doc_id,
    }


@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    doc_text = load_doc_text(req.doc_id)
    source_text = load_source(req.source)
    sections = []
    if doc_text:
        sections.append(f"[Attached PDF/Note context]\n{doc_text}")
    if source_text:
        sections.append(f"[Knowledge source: {req.source}]\n{source_text}")
    sections.append(f"[User message]\n{req.message}")
    prompt = "\n\n".join(sections) if len(sections) > 1 else req.message
    save_memory(req.message)
    WORLD_STATE["memories"] = (WORLD_STATE["memories"] + [req.message.strip()])[-6:]
    reply, _ = generate_reply(prompt)
    return {"reply": reply}


@app.get("/world")
def get_world():
    return {"world": WORLD_STATE}


@app.get("/nodes")
def get_nodes():
    return {"nodes": WORLD_STATE["nodes"]}


@app.post("/npc/interact")
def interact_endpoint(req: InteractRequest):
    action_text = (req.action or req.player_action or "").strip()
    if not action_text:
        raise HTTPException(status_code=422, detail="Provide either 'action' or 'player_action'")

    doc_text = load_doc_text(req.doc_id)
    prompt = (
        action_text
        if not doc_text
        else f"[Attached PDF/Note context]\n{doc_text}\n\n[Action]\n{action_text}"
    )
    save_memory(action_text)
    reply, mode = generate_reply(prompt)
    WORLD_STATE["memories"] = (WORLD_STATE["memories"] + [action_text])[-6:]

    return {
        "mode": mode,
        "recent_memories": WORLD_STATE["memories"],
        "reply": reply,
    }


@app.post("/gtc-u/analyze")
def gtc_u_analyze(payload: dict):
    return gtc_u_full_run(
        user_request=str(payload.get("request", "")),
        impulse=payload.get("impulse"),
        impulse_source_id=str(payload.get("source_id", "api")),
        test_mode=bool(payload.get("test_mode", False)),
    )
