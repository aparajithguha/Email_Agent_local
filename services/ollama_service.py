from langchain_ollama import ChatOllama
from config import OLLAMA_MODEL

print(f"[DEBUG] Initializing Ollama with model: {OLLAMA_MODEL}")

llm = ChatOllama(
    model=OLLAMA_MODEL,
    timeout=60,
    request_timeout=60
)