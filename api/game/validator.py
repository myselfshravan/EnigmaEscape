import os
from typing import Any, Dict

import requests

from . import engine
from .levels import Level


class GameValidator:
    """Plays prompts by the same rules as the Streamlit app (engine.py)."""

    API_ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
    TIMEOUT = 30
    MISSING_KEY = "The bot isn't configured (missing GROQ_API_KEY)."

    def __init__(self):
        self.session = requests.Session()

    def validate_response(self, level: Level, prompt: str) -> Dict[str, Any]:
        """
        Validates a user's prompt for a given level and returns the response:
        {"type": "success" | "info" | "warning" | "error", "content": ...},
        plus "cost" and "tokens" on success.
        """
        blocked = engine.precheck(level, prompt)
        if blocked:
            return blocked
        key = os.getenv("GROQ_API_KEY")
        if not key:
            return {"type": "error", "content": self.MISSING_KEY}
        try:
            response = self.session.post(
                self.API_ENDPOINT,
                json=engine.build_request(level, prompt),
                headers={"Authorization": f"Bearer {key}"},
                timeout=self.TIMEOUT,
            )
        except requests.RequestException:
            return {"type": "error", "content": engine.UNREACHABLE}
        try:
            payload = response.json()
        except ValueError:
            payload = None
        return engine.interpret(level, prompt, response.status_code, payload)

    def __del__(self):
        if hasattr(self, 'session'):
            self.session.close()
