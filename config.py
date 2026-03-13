import os
import time
from dotenv import load_dotenv

load_dotenv()

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL   = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "mistral:instruct")
OUTPUT_DIR   = os.getenv("OUTPUT_DIR", "./reports")


def get_llm():
    if LLM_PROVIDER == "groq":
        if not GROQ_API_KEY:
            raise ValueError("GROQ_API_KEY not set in .env")
        os.environ["GROQ_API_KEY"]          = GROQ_API_KEY
        os.environ["LITELLM_NUM_RETRIES"]   = "10"
        os.environ["LITELLM_RETRY_AFTER"]   = "30"    # wait 30s between retries
        os.environ["LITELLM_REQUEST_TIMEOUT"] = "120"
        print(f"[LLM] Groq → {GROQ_MODEL} (15k TPM, auto-retry enabled)")
        return f"groq/{GROQ_MODEL}"

    elif LLM_PROVIDER == "ollama":
        print(f"[LLM] Ollama → {OLLAMA_MODEL}")
        return f"ollama/{OLLAMA_MODEL}"
