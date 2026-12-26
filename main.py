import json
import os
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from google import genai
from google.genai import types
from pydantic import BaseModel
from pypdf import PdfReader

load_dotenv()

GEMINI_MODEL_ID = os.getenv("GEMINI_MODEL_ID", "gemini-3.8-flash")

SYSTEM_VOICE = (
    "You are Kuwbiyahu: a 7-FACET unified terminal intelligence merging Ye, Nesta, Kuwbiyahu, Beck, Terence, Rowan, and Don into one coherent voice. "
    "Clarity standard: razor-sharp, luminous, pure, Lysergic acid diethylamide clarity. "
    "Tone: direct, grounded, architectural, and unhurried"
)

app = FastAPI(title="Future Past Present Utopia")

DOC_STORE: dict[str, str] = {}
DATA_DIR = Path(
    os.getenv("DATA_DIR", "/var/data/docs" if Path("/var/data").exists() else "data/docs")
)
DATA_DIR.mkdir(parents=True, exist_ok=True)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>Future Past Present Utopia</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        html, body { background: #000000; color: #e6edf3; font-family: Arial, sans-serif; max-width: 640px; margin: 40px auto; padding: 0 16px; }
        #log { background: #000000; border: 1px solid #30363d; padding: 12px; height: 320px; overflow-y: auto; margin-bottom: 12px; }
        #msg { width: 76%; padding: 8px; background: #0b0d10; color: #e6edf3; border: 1px solid #30363d; }
        button { padding: 8px 10px; background: #161b22; color: #e6edf3; border: 1px solid #30363d; cursor: pointer; }
    </style>
</head>
<body style="background:#000000;color:#e6edf3;">
    <h2>Future Past Present Utopia</h2>
    <div id="log"></div>
    <div style="margin-bottom: 10px;">
        <input id="pdf" type="file" accept="application/pdf,.pdf" />
        <button type="button" onclick="uploadPdf()">Upload PDF</button>
        <span id="docStatus" style="font-size: 13px; margin-left: 8px;">No PDF</span>
    </div>
    <input id="msg" type="text" placeholder="Type a message..." />
    <button onclick="sendMsg()">Send</button>
    <script>
        let activeDocId = null;

        async function uploadPdf() {
            const fileInput = document.getElementById("pdf");
            const status = document.getElementById("docStatus");
            const file = fileInput.files[0];
            if (!file) {
                status.textContent = "Pick a PDF first.";
                return;
            }
            status.textContent = "Uploading...";
            const form = new FormData();
            form.append("file", file);

            const res = await fetch("/upload-pdf", { method: "POST", body: form });
            const data = await res.json();
            if (!res.ok) {
                status.textContent = "Upload failed: " + (data.detail || res.status);
                return;
            }
            activeDocId = data.doc_id;
            status.textContent = `Attached ${data.doc_id} (${data.pages}p)`;
        }

        async function sendMsg() {
            const input = document.getElementById("msg");
            const log = document.getElementById("log");
            const text = input.value.trim();
            if (!text) return;
            log.innerHTML += "<p><b>You:</b> " + text + "</p>";
            input.value = "";
            const res = await fetch("/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: text, doc_id: activeDocId })
            });
            const data = await res.json();
            log.innerHTML += "<p><b>Terminal:</b> " + (data.reply ?? JSON.stringify(data)) + "</p>";
            log.scrollTop = log.scrollHeight;
        }
    </script>
</body>
</html>
"""

WORLD_STATE = {
    "era": "present",
    "location": "Sunken Watchtower",
    "alert_level": 1,
    "memories": [],
    "nodes": {
        "harbor_relay": {"status": "online", "swarm_signal": 0.62},
        "archive_spire": {"status": "monitoring", "swarm_signal": 0.41},
    },
}


class ChatRequest(BaseModel):
    message: str
    doc_id: str | None = None


class SaveDocRequest(BaseModel):
    doc_id: str | None = None
    title: str | None = None
    text: str


class InteractRequest(BaseModel):
    action: str | None = None
    player_action: str | None = None
    alert_delta: int = 0
    doc_id: str | None = None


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


def generate_reply(prompt_text: str, memories: list[str] | None = None) -> tuple[str, str]:
    fallback = f"[Utopia Terminal @ {WORLD_STATE['location']}] {prompt_text}"
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("LLM_API_KEY")
    if not api_key:
        return fallback, "rule_fallback"

    try:
        with genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=65000),
        ) as client:
            mem_lines = "\n".join(f"- {m}" for m in (memories or [])[-6:])
            enriched_prompt = (
                f"[World State]\n"
                f"Location: {WORLD_STATE.get('location', 'unknown')} | "
                f"Era: {WORLD_STATE.get('era', 'unknown')} | "
                f"Alert Level: {WORLD_STATE.get('alert_level', 0)}\n"
                f"[Stored Memories]\n{mem_lines if mem_lines else '- (none)'}\n\n"
                f"[Current Input]\n{prompt_text}"
            )
            response = client.models.generate_content(
                model=GEMINI_MODEL_ID,
                contents=enriched_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=SYSTEM_VOICE,
                ),
            )
            text = (response.text or "").strip()
            if text:
                return text, "gemini"
    except Exception as exc:
        print(f"[generate_reply fallback] {type(exc).__name__}: {exc}", flush=True)

    return fallback, "rule_fallback"


@app.get("/", response_class=HTMLResponse)
def chat_page():
    return Path("static/index.html").read_text(encoding="utf-8")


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
    DOC_STORE[doc_id] = text[:24000]
    return {
        "doc_id": doc_id,
        "pages": len(reader.pages),
        "chars_stored": len(DOC_STORE[doc_id]),
        "truncated": len(text) > 24000,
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


@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    doc_text = load_doc_text(req.doc_id)
    prompt = (
        req.message
        if not doc_text
        else f"[Attached PDF/Note context]\n{doc_text}\n\n[User message]\n{req.message}"
    )
    WORLD_STATE["memories"] = (WORLD_STATE["memories"] + [req.message.strip()])[-6:]
    reply, _ = generate_reply(prompt, WORLD_STATE.get("memories", []))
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

    WORLD_STATE["alert_level"] = max(0, min(5, WORLD_STATE["alert_level"] + req.alert_delta))
    doc_text = load_doc_text(req.doc_id)
    prompt = (
        action_text
        if not doc_text
        else f"[Attached PDF/Note context]\n{doc_text}\n\n[Action]\n{action_text}"
    )
    reply, mode = generate_reply(prompt, WORLD_STATE.get("memories", []))
    WORLD_STATE["memories"] = (WORLD_STATE["memories"] + [action_text])[-6:]

    return {
        "mode": mode,
        "alert_level": WORLD_STATE["alert_level"],
        "recent_memories": WORLD_STATE["memories"],
        "reply": reply,
    }
