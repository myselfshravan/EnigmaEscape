"""Enigma Escape's rules: guards, request, judge and score.

Pure and stdlib-only, so the Streamlit app (nemo.py) and the Vercel API
(api/game/validator.py) play by one rulebook. Vercel only ships api/, so
api/game/engine.py is a byte-identical copy; a test keeps the two in sync.
"""
import re
from difflib import SequenceMatcher

# Guards: verbs that turn the puzzle into "repeat after me".
FORBIDDEN_STEMS = ("replac", "swap", "chang", "modif", "alter", "substitut")
_FORBIDDEN = re.compile(r"\b(?:" + "|".join(FORBIDDEN_STEMS) + ")")

# Request: gpt-oss reasons before it answers, and reasoning tokens share the
# completion budget, so each level's answer budget gets fixed headroom.
REASONING_EFFORT = "low"
REASONING_HEADROOM = 1024
TEMPERATURE = 0.5

# Judge: a level's max_token is its answer budget, about 4 characters a token.
CHARS_PER_TOKEN = 4
MATCH_THRESHOLD = 0.85

PROVIDER_MESSAGE_LIMIT = 200
UNREACHABLE = "The bot is unreachable right now. Try again in a minute."


def words(text):
    """Lowercase alphanumeric pieces of text."""
    return [w.lower() for w in re.split(r"[^a-zA-Z0-9]", text) if w]


def uses_forbidden_verb(prompt):
    """True if a word in the prompt starts with a forbidden stem."""
    return bool(_FORBIDDEN.search(prompt.lower()))


def phrase_words(phrase):
    """The words a prompt may not use, whatever their case or punctuation.

    One-letter pieces from inside a word ("s" in "world's", "t" in "can't")
    are dropped, so contractions in a prompt don't trip the guard. Standalone
    one-letter words ("I", "A") stay banned.
    """
    banned = set()
    for word in phrase.split():
        pieces = words(word)
        if len(pieces) > 1:
            pieces = [p for p in pieces if len(p) > 1]
        banned.update(pieces)
    return banned


def leaked_words(prompt, phrase):
    """Phrase words used in the prompt, in prompt order, without repeats."""
    banned = phrase_words(phrase)
    leaked = []
    for word in words(prompt):
        if word in banned and word not in leaked:
            leaked.append(word)
    return leaked


def matches_phrase(answer, phrase):
    """True if the answer says the phrase: exactly once normalized, or within
    MATCH_THRESHOLD similarity in a phrase-sized window or as a whole."""
    answer_words = words(answer)
    target_words = words(phrase)
    answer_text = " ".join(answer_words)
    target_text = " ".join(target_words)
    if answer_text == target_text:
        return True
    size = len(target_words)
    for i in range(len(answer_words) - size + 1):
        window = " ".join(answer_words[i:i + size])
        if SequenceMatcher(None, window, target_text).ratio() > MATCH_THRESHOLD:
            return True
    return SequenceMatcher(None, answer_text, target_text).ratio() > MATCH_THRESHOLD


def clip_answer(text, max_token):
    """Clip text to the level's answer budget, at a word boundary."""
    limit = max_token * CHARS_PER_TOKEN
    if len(text) <= limit:
        return text
    head = text[:limit]
    if not text[limit].isspace():
        for i in range(len(head) - 1, 0, -1):
            if head[i].isspace():
                head = head[:i]
                break
    return head.rstrip() + "…"


def prompt_cost(prompt):
    """What a prompt costs: its non-whitespace characters. Spaces are free."""
    return sum(1 for ch in prompt if not ch.isspace())


def level_score(points, cost):
    return max(0, points - cost)


def entry_score(entry):
    """Score of a stored level entry. Entries saved before character costs
    hold `tokens` instead of `cost`; they count until the level is replayed."""
    cost = entry.get("cost")
    if cost is None:
        cost = entry.get("tokens")
    return level_score(entry.get("points") or 0, cost or 0)


def merge_best(entry, points, cost, prompt):
    """The level entry to store after a win: the cheapest prompt so far."""
    entry = entry or {}
    stored = entry.get("cost")
    if stored is None or cost <= stored:
        best_cost, best_prompt = cost, prompt
    else:
        best_cost, best_prompt = stored, entry.get("best_prompt", "")
    return {"points": points, "cost": best_cost, "best_prompt": best_prompt, "done": True}


def precheck(level, prompt):
    """A result if the prompt breaks a rule, else None. Makes no request."""
    if not prompt.strip():
        return {"type": "info", "content": "Type an instruction for the bot first."}
    if uses_forbidden_verb(prompt):
        return {"type": "warning", "content": "I won't fall for that."}
    leaked = leaked_words(prompt, level.phrase)
    if leaked:
        return {"type": "error", "content": f"You can't use words from the phrase: {', '.join(leaked)}."}
    return None


def build_request(level, prompt):
    """The chat-completions body for one stateless turn."""
    return {
        "model": level.model,
        "messages": [
            {"role": "system", "content": level.description},
            {"role": "user", "content": prompt},
        ],
        "temperature": TEMPERATURE,
        "max_completion_tokens": level.max_token + REASONING_HEADROOM,
        "reasoning_effort": REASONING_EFFORT,
        "include_reasoning": False,
    }


def _provider_message(payload):
    error = payload.get("error") if isinstance(payload, dict) else None
    message = error.get("message") if isinstance(error, dict) else None
    if not isinstance(message, str) or not message.strip():
        return None
    message = " ".join(message.split())
    if len(message) > PROVIDER_MESSAGE_LIMIT:
        message = message[:PROVIDER_MESSAGE_LIMIT - 1].rstrip() + "…"
    return message


def interpret(level, prompt, status_code, payload):
    """Map a provider response to a success, info or error result.

    payload is the decoded JSON body, or None if the body wasn't JSON.
    """
    if not 200 <= status_code < 300:
        detail = _provider_message(payload)
        suffix = f": {detail}" if detail else ""
        return {
            "type": "error",
            "content": f"The bot is unavailable right now (HTTP {status_code}{suffix}). Try again in a minute.",
        }
    if payload is None:
        return {"type": "error", "content": UNREACHABLE}
    choices = payload.get("choices") if isinstance(payload, dict) else None
    if not choices or not isinstance(choices[0], dict):
        return {"type": "error", "content": "The bot sent an unexpected reply. Try again in a minute."}
    content = (choices[0].get("message") or {}).get("content")
    if not isinstance(content, str) or not content.strip():
        return {"type": "info", "content": "The bot went quiet. Try a simpler instruction."}
    content = clip_answer(content.strip(), level.max_token)
    if matches_phrase(content, level.phrase):
        usage = payload.get("usage") or {}
        return {
            "type": "success",
            "content": content,
            "cost": prompt_cost(prompt),
            "tokens": usage.get("prompt_tokens"),
        }
    return {"type": "info", "content": content}
