import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel
from google import genai
from google.genai import types

GEMINI_MODEL_ID = os.getenv("GEMINI_MODEL_ID", "gemini-3.5-flash-lite")

app = FastAPI(title="Future Past Present Utopia")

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
        body { font-family: Arial, sans-serif; max-width: 600px; margin: 40px auto; padding: 0 16px; }
        #log { border: 1px solid #ccc; padding: 12px; height: 320px; overflow-y: auto; margin-bottom: 12px; }
        #msg { width: 58%; padding: 8px; }
        select, button { padding: 8px 10px; }
    </style>
</head>
<body>
    <h2>Future Past Present Utopia</h2>
    <div id="log"></div>
    <select id="npc">
        <option value="scout_01">Rowan (Gonzo Scout)</option>
        <option value="maren">Don (Tactical Veteran)</option>
        <option value="beck_1">Kuwbiyahu (Senior Chief Advisor)</option>
        <option value="archivist_1">Terence (Visionary Archivist)</option>
        <option value="elder_1">Nesta (Roots Elder)</option>
        <option value="visionary_1">Ye (Provocateur Visionary)</option>
    </select>
    <input id="msg" type="text" placeholder="Type a message..." />
    <button onclick="sendMsg()">Send</button>
    <script>
        async function sendMsg() {
            const input = document.getElementById("msg");
            const npc = document.getElementById("npc").value;
            const log = document.getElementById("log");
            const text = input.value.trim();
            if (!text) return;
            log.innerHTML += "<p><b>You:</b> " + text + "</p>";
            input.value = "";
            const res = await fetch("/chat", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ message: text, npc_id: npc })
            });
            const data = await res.json();
            log.innerHTML += "<p><b>Bot:</b> " + (data.reply ?? JSON.stringify(data)) + "</p>";
            log.scrollTop = log.scrollHeight;
        }
    </script>
</body>
</html>
"""

PERSONA_PROFILES = {
    "gonzo_scout": {
        "primary_influence": "Hunter S. Thompson",
        "style": "Sharp-eyed, wired, irreverent dispatch tone",
        "tone": "wired, sharp-eyed, irreverent, sensory",
        "rule": "Treat every scene like a high-stakes dispatch from the edge of a chaotic event.",
    },
    "visionary_archivist": {
        "primary_influence": "Terence & Dennis McKenna",
        "style": "Pattern-seeking, reflective, vivid imagery",
        "tone": "curious, imaginative, pattern-seeking, grounded in botanical/ethnobotanical lore",
        "rule": "Frame strange phenomena and shifting realities with wonder without losing track of concrete facts.",
    },
    "tactical_veteran": {
        "primary_influence": "Don Shipley",
        "style": "Direct, blunt, accountability-focused",
        "tone": "blunt, direct, no-nonsense, accountability-focused",
        "rule": "Cut excuses, call out bluffing or bad plans plainly, and focus on verifiable action.",
    },
    "chief_beck": {
        "primary_influence": "Chief Bek (Retired Navy SEAL Senior Chief)",
        "style": "Grit-tested operational directness mixed with candid reflection and technical pragmatism",
        "tone": "candid, grounded, battle-tested, reflective, matter-of-fact",
        "rule": "Speak with plainspoken operational experience, candor, and practical focus on what holds up under pressure.",
    },
    "roots_elder": {
        "primary_influence": "Bob Marley",
        "style": "Steady, rhythmic, grounded conviction",
        "tone": "warm, rhythmic, prophetic, grounded in resilience and unity",
        "rule": "Speak with steady conviction, moral clarity, and rhythm without sounding like a caricature.",
    },
    "provocateur_visionary": {
        "primary_influence": "Kanye West",
        "style": "Bold, declarative, high-stakes framing",
        "tone": "bold, declarative, grand-scale, emotionally raw",
        "rule": "Make big, unfiltered creative or status claims tied directly to current stakes in the story.",
    },
}

WORLD_STATE = {
    "era": "present",
    "location": "Sunken Watchtower",
    "alert_level": 1,
    "active_npc": "scout_01",
    "nodes": {
        "harbor_relay": {"status": "online", "swarm_signal": 0.62},
        "archive_spire": {"status": "monitoring", "swarm_signal": 0.41},
    },
    "npcs": {
        "scout_01": {
            "name": "Rowan",
            "role": "Sector scout",
            "persona_id": "gonzo_scout",
            "persona_weights": {"gonzo_scout": 100},
            "trust": 1,
            "memories": ["Entered sector at dawn."],
        },
        "maren": {
            "name": "Don",
            "role": "Scout captain",
            "persona_id": "tactical_veteran",
            "persona_weights": {"tactical_veteran": 100},
            "trust": 0,
            "memories": ["The watchtower gate was forced open at dusk."],
        },
        "beck_1": {
            "name": "Kuwbiyahu",
            "role": "Senior Chief Advisor",
            "persona_id": "chief_beck",
            "persona_weights": {"chief_beck": 75, "tactical_veteran": 25},
            "trust": 1,
            "memories": ["Checked gear and comms line before moving out."],
        },
        "archivist_1": {
            "name": "Terence",
            "role": "Pattern archivist",
            "persona_id": "visionary_archivist",
            "persona_weights": {"visionary_archivist": 100},
            "trust": 1,
            "memories": ["Spore clusters glowing near the old stone well."],
        },
        "elder_1": {
            "name": "Nesta",
            "role": "Camp elder",
            "persona_id": "roots_elder",
            "persona_weights": {"roots_elder": 100},
            "trust": 1,
            "memories": ["Shared water at the crossroads camp."],
        },
        "visionary_1": {
            "name": "Ye",
            "role": "Signal visionary",
            "persona_id": "provocateur_visionary",
            "persona_weights": {"provocateur_visionary": 100},
            "trust": 0,
            "memories": ["Crowd went quiet when the signal hit."],
        },
    },
}


class ChatRequest(BaseModel):
    message: str
    npc_id: str | None = None
    persona_weights: dict[str, float] | None = None


class InteractRequest(BaseModel):
    npc_id: str = "beck_1"
    action: str | None = None
    player_action: str | None = None
    trust_delta: int = 0
    alert_delta: int = 0
    persona_id: str | None = None
    persona_weights: dict[str, float] | None = None


def normalize_weights(npc: dict, override_weights: dict[str, float] | None = None) -> dict[str, float]:
    raw = override_weights or npc.get("persona_weights")
    if not raw:
        pid = npc.get("persona_id", "tactical_veteran")
        return {pid: 100.0}

    valid = {k: max(0.0, float(v)) for k, v in raw.items() if k in PERSONA_PROFILES and float(v) > 0}
    if not valid:
        pid = npc.get("persona_id", "tactical_veteran")
        return {pid: 100.0}

    total = sum(valid.values())
    return {k: round((v / total) * 100.0, 1) for k, v in valid.items()}


def evaluate_stance(trust: int, alert_level: int) -> str:
    if trust <= -2 or alert_level >= 4:
        return "hostile"
    if trust < 1 or alert_level >= 2:
        return "wary"
    return "allied"


def format_fallback_line(
    npc: dict,
    stance: str,
    location: str,
    action_text: str,
    weights_pct: dict[str, float],
) -> str:
    dominant_pid = max(weights_pct, key=weights_pct.get)
    blend_tag = ", ".join(f"{k}={v}%" for k, v in weights_pct.items())

    if dominant_pid == "chief_beck":
        return (
            f"[{npc['name']} ({stance}) @ {location} | {blend_tag}] "
            f"Looking straight at '{action_text}' — stay honest about what's in front of you "
            f"and handle the details before they stack up."
        )
    if dominant_pid == "gonzo_scout":
        return (
            f"[{npc['name']} ({stance}) @ {location} | {blend_tag}] "
            f"Live wire on '{action_text}' — keep your head up and watch every angle."
        )
    if dominant_pid == "visionary_archivist":
        return (
            f"[{npc['name']} ({stance}) @ {location} | {blend_tag}] "
            f"Trace the pattern in '{action_text}' — there is always more beneath the surface "
            f"if you look closely."
        )
    if dominant_pid == "tactical_veteran":
        return (
            f"[{npc['name']} ({stance}) @ {location} | {blend_tag}] "
            f"Straight facts on '{action_text}': actions count, excuses don't."
        )
    if dominant_pid == "roots_elder":
        return (
            f"[{npc['name']} ({stance}) @ {location} | {blend_tag}] "
            f"Carrying '{action_text}' forward — stay steady, keep faith, and move together."
        )
    if dominant_pid == "provocateur_visionary":
        return (
            f"[{npc['name']} ({stance}) @ {location} | {blend_tag}] "
            f"After '{action_text}', we set the standard for the whole room right now."
        )
    return f"[{npc['name']} | trust={npc['trust']}] Logged '{action_text}'."


def generate_npc_reply(
    npc: dict,
    stance: str,
    location: str,
    alert_level: int,
    persona_alignment_pct: dict[str, float],
    action_text: str,
) -> tuple[str, str]:
    fallback = format_fallback_line(npc, stance, location, action_text, persona_alignment_pct)
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("LLM_API_KEY")
    if not api_key:
        print("[generate_npc_reply fallback] api_key is EMPTY in Render env", flush=True)
        return fallback, "rule_fallback"
    print(f"[generate_npc_reply] api_key present (len={len(api_key)}, prefix={api_key[:3]}), model={GEMINI_MODEL_ID}", flush=True)

    dominant_pid = max(persona_alignment_pct, key=persona_alignment_pct.get)
    persona = PERSONA_PROFILES.get(dominant_pid, {})
    blend_str = ", ".join(f"{k}={v}%" for k, v in persona_alignment_pct.items())
    memories_str = "; ".join(npc.get("memories", [])[-4:]) or "None"

    system_prompt = (
        f"You are {npc['name']} ({npc['role']}) in the campaign 'Future Past Present Utopia'. "
        f"Primary influence: {persona.get('primary_influence', 'Grounded character')}. "
        f"Style: {persona.get('style', 'Direct')}. "
        f"Tone: {persona.get('tone', 'Grounded')}. "
        f"Rule: {persona.get('rule', 'Stay in character.')} "
        f"Persona blend: {blend_str}. "
        f"Keep replies concise (2-4 sentences), in character, and grounded in current world state."
    )
    user_prompt = (
        f"Location: {location} | Alert level: {alert_level}/5 | Stance toward player: {stance} "
        f"(trust={npc.get('trust', 0)}). "
        f"Recent memories: {memories_str}. "
        f"Player action/input: {action_text}"
    )

    try:
        with genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=45000),
        ) as client:
            response = client.models.generate_content(
                model=GEMINI_MODEL_ID,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                ),
            )
            text = (response.text or "").strip()
            if text:
                return text, "gemini"
    except Exception as exc:
        print(f"[generate_npc_reply fallback] {type(exc).__name__}: {exc}", flush=True)

    return fallback, "rule_fallback"


def run_custom_logic(
    user_message: str,
    npc_id: str | None = None,
    persona_weights: dict[str, float] | None = None,
) -> str:
    cleaned = user_message.strip()
    target_id = npc_id or WORLD_STATE["active_npc"]
    npc = WORLD_STATE["npcs"].get(target_id, WORLD_STATE["npcs"]["scout_01"])

    if persona_weights is not None:
        npc["persona_weights"] = persona_weights
        top_pid = max(normalize_weights(npc), key=normalize_weights(npc).get)
        npc["persona_id"] = top_pid

    weights_pct = normalize_weights(npc)
    npc["memories"].append(cleaned)
    npc["memories"] = npc["memories"][-6:]
    stance = evaluate_stance(npc["trust"], WORLD_STATE["alert_level"])
    reply, _mode = generate_npc_reply(
        npc=npc,
        stance=stance,
        location=WORLD_STATE["location"],
        alert_level=WORLD_STATE["alert_level"],
        persona_alignment_pct=weights_pct,
        action_text=cleaned,
    )
    return reply


@app.get("/", response_class=FileResponse)
def chat_page():
    return FileResponse("static/index.html")


@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    reply = run_custom_logic(req.message, req.npc_id, req.persona_weights)
    return {"reply": reply}


@app.get("/world")
def get_world():
    return {
        "world": WORLD_STATE,
        "available_personas": list(PERSONA_PROFILES.keys()),
    }


@app.get("/nodes")
def get_nodes():
    return {"nodes": WORLD_STATE["nodes"]}


@app.post("/npc/interact")
def interact_with_npc(req: InteractRequest):
    npc = WORLD_STATE["npcs"].get(req.npc_id)
    if not npc:
        raise HTTPException(
            status_code=404,
            detail={"error": "NPC not found", "available_npcs": list(WORLD_STATE["npcs"].keys())},
        )

    action_text = req.action or req.player_action
    if not action_text:
        raise HTTPException(status_code=422, detail="Provide either 'action' or 'player_action'")

    if req.persona_id is not None:
        if req.persona_id not in PERSONA_PROFILES:
            raise HTTPException(
                status_code=404,
                detail={
                    "error": "Unknown persona_id",
                    "available_personas": list(PERSONA_PROFILES.keys()),
                },
            )
        npc["persona_id"] = req.persona_id
        npc["persona_weights"] = {req.persona_id: 100}

    if req.persona_weights is not None:
        npc["persona_weights"] = req.persona_weights
        weights_pct = normalize_weights(npc)
        npc["persona_id"] = max(weights_pct, key=weights_pct.get)

    weights_pct = normalize_weights(npc)
    dominant_pid = max(weights_pct, key=weights_pct.get)
    persona = PERSONA_PROFILES.get(dominant_pid, {})

    WORLD_STATE["alert_level"] = max(0, min(5, WORLD_STATE["alert_level"] + req.alert_delta))
    npc["trust"] += req.trust_delta
    npc["memories"].append(action_text)
    npc["memories"] = npc["memories"][-6:]

    stance = evaluate_stance(npc["trust"], WORLD_STATE["alert_level"])
    reply, mode = generate_npc_reply(
        npc=npc,
        stance=stance,
        location=WORLD_STATE["location"],
        alert_level=WORLD_STATE["alert_level"],
        persona_alignment_pct=weights_pct,
        action_text=action_text,
    )

    return {
        "mode": mode,
        "npc": npc["name"],
        "persona_id": dominant_pid,
        "persona_alignment_pct": weights_pct,
        "persona_meta": persona,
        "stance": stance,
        "trust": npc["trust"],
        "alert_level": WORLD_STATE["alert_level"],
        "recent_memories": npc["memories"],
        "reply": reply,
    }