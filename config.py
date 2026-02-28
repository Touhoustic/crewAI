"""
config.py — LLM Configuration
Supports:
  1. Groq API (FREE, fast, cloud) — recommended default
  2. Ollama (local, GPU) — for full offline/airgapped pentest
"""
import os
from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_ollama import ChatOllama

load_dotenv()

# ─────────────────────────────────────────────
# LLM SELECTION  →  set LLM_PROVIDER in .env
# ─────────────────────────────────────────────
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq")   # "groq" | "ollama"

# ── Groq (free tier) ─────────────────────────
GROQ_API_KEY   = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL     = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")   # best free model

# ── Ollama (local GPU) ────────────────────────
OLLAMA_HOST    = os.getenv("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL   = os.getenv("OLLAMA_MODEL", "mistral:instruct")         # or llama3.2, deepseek-r1

# ── Target ────────────────────────────────────
TARGET_IP      = os.getenv("TARGET_IP", "")
TARGET_SCOPE   = os.getenv("TARGET_SCOPE", "")      # CIDR or hostname
OUTPUT_DIR     = os.getenv("OUTPUT_DIR", "./reports")


def get_llm(temperature: float = 0.1):
    """Return the configured LLM instance."""
    if LLM_PROVIDER == "groq":
        if not GROQ_API_KEY:
            raise ValueError(
                "GROQ_API_KEY is not set. Get a free key at https://console.groq.com\n"
                "Or set LLM_PROVIDER=ollama to use a local model."
            )
        print(f"[LLM] Using Groq API → {GROQ_MODEL}")
        return ChatGroq(
            api_key=GROQ_API_KEY,
            model=GROQ_MODEL,
            temperature=temperature,
        )

    elif LLM_PROVIDER == "ollama":
        print(f"[LLM] Using Ollama (local GPU) → {OLLAMA_MODEL} @ {OLLAMA_HOST}")
        return ChatOllama(
            base_url=OLLAMA_HOST,
            model=OLLAMA_MODEL,
            temperature=temperature,
        )

    else:
        raise ValueError(f"Unknown LLM_PROVIDER: {LLM_PROVIDER}. Use 'groq' or 'ollama'.")
