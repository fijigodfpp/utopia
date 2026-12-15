from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str

def run_custom_logic(user_message: str) -> str:
    cleaned = user_message.strip()
    return f"Live Python Backend received: {cleaned}"

@app.get("/")
def health_check():
    return {"status": "online"}

@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    reply = run_custom_logic(req.message)
    return {"reply": reply}
