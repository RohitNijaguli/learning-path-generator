"""Central configuration. Values come from (in order): Streamlit secrets, a .env file, environment variables.
Never hard-code real keys in this file - copy .env.example to .env and fill it in."""
import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def _get(name: str, default: str = "") -> str:
    try:
        import streamlit as st
        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:
        pass
    return os.getenv(name, default)


GEMINI_API_KEY = _get("GEMINI_API_KEY")
YOUTUBE_MCP_URL = _get("YOUTUBE_MCP_URL")
GOOGLE_DRIVE_MCP_URL = _get("GOOGLE_DRIVE_MCP_URL")
NOTION_MCP_URL = _get("NOTION_MCP_URL")
COMPOSIO_API_KEY = _get("COMPOSIO_API_KEY")

GEMINI_MODEL = _get("GEMINI_MODEL", "gemini-2.5-flash")
