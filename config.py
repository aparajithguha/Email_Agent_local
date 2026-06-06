from dotenv import load_dotenv
import os

load_dotenv()

YAHOO_EMAIL = os.getenv("YAHOO_EMAIL")
YAHOO_APP_PASSWORD = os.getenv("YAHOO_APP_PASSWORD")
OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "gemma4:e2b"
)
INBOX_FETCH_LIMIT = int(
    os.getenv("INBOX_FETCH_LIMIT", "12")
)
