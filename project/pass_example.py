"""
Template for local keys. Copy to pass_.py and fill your values.
pass_.py is gitignored and loaded by run_with_keys.py
"""

# =========================
# Finam TradeAPI
# =========================

FINAM_ACCESS_TOKEN = ""  # Secret Token for exchanging JWT
FINAM_ACCOUNT_ID = "TRQD05:385123"  # example format
FINAM_API_BASE_URL = "https://api.finam.ru"

# =========================
# LLM Keys
# =========================

OPENROUTER_API_KEY = ""  # recommended
OPENAI_API_KEY = ""
GIGACHAT_AUTH_KEY = ""
GIGACHAT_CLIENT_ID = ""
GIGACHAT_CLIENT_SECRET = ""

def set_env_variables():
    import os
    if FINAM_ACCESS_TOKEN:
        os.environ["FINAM_ACCESS_TOKEN"] = FINAM_ACCESS_TOKEN
    if FINAM_ACCOUNT_ID:
        os.environ["FINAM_ACCOUNT_ID"] = FINAM_ACCOUNT_ID
    if FINAM_API_BASE_URL:
        os.environ["FINAM_API_BASE_URL"] = FINAM_API_BASE_URL
    if OPENROUTER_API_KEY:
        os.environ["OPENROUTER_API_KEY"] = OPENROUTER_API_KEY
    if OPENAI_API_KEY:
        os.environ["OPENAI_API_KEY"] = OPENAI_API_KEY
    if GIGACHAT_AUTH_KEY:
        os.environ["GIGACHAT_AUTH_KEY"] = GIGACHAT_AUTH_KEY
    if GIGACHAT_CLIENT_ID:
        os.environ["GIGACHAT_CLIENT_ID"] = GIGACHAT_CLIENT_ID
    if GIGACHAT_CLIENT_SECRET:
        os.environ["GIGACHAT_CLIENT_SECRET"] = GIGACHAT_CLIENT_SECRET
    print("✅ Переменные окружения установлены из pass.py")

