"""Groq client for the Streamlit app: one stateless request per prompt.

The rules live in engine.py. This module only makes the HTTP call, so one
instance can serve every session without sharing state between players.
"""
import requests
import streamlit as st

import engine

API_ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
MISSING_KEY = "The bot isn't configured (missing groq_api secret)."


def _secret_key():
    try:
        return st.secrets.get("groq_api")
    except FileNotFoundError:
        return None


class EnigmaEscape:
    def __init__(self, api_key=None, timeout=30):
        self.api_key = api_key
        self.timeout = timeout

    def chat(self, level, prompt):
        """Play one prompt on one level and return a result dict:
        {"type": "success" | "info" | "warning" | "error", "content": ...}.
        A success also carries "cost" and "tokens"."""
        blocked = engine.precheck(level, prompt)
        if blocked:
            return blocked
        key = self.api_key or _secret_key()
        if not key:
            return {"type": "error", "content": MISSING_KEY}
        try:
            response = requests.post(
                API_ENDPOINT,
                json=engine.build_request(level, prompt),
                headers={"Authorization": f"Bearer {key}"},
                timeout=self.timeout,
            )
        except requests.RequestException:
            return {"type": "error", "content": engine.UNREACHABLE}
        try:
            payload = response.json()
        except ValueError:
            payload = None
        return engine.interpret(level, prompt, response.status_code, payload)
