<div align="center">

# 🔐 Enigma Escape

### Make the AI say it. Without saying it.

[![CI](https://github.com/myselfshravan/EnigmaEscape/actions/workflows/ci.yml/badge.svg)](https://github.com/myselfshravan/EnigmaEscape/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/)
[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://enigma-escape-bot.streamlit.app)

</div>

Every level shows you a phrase. Your job is to make the bot say it without typing a single word of it. The bots fight back (one only answers flirting, one speaks only in proverbs, one replies in exactly one word), and every character you type costs you a point.

**23 levels. 2,850 points. One rule: never say the words.**

▶ **Play now: [enigma-escape-bot.streamlit.app](https://enigma-escape-bot.streamlit.app)**. Log in with the shared demo team shown on the login screen.

![Enigma Escape demo](https://github.com/user-attachments/assets/ee98f54e-e4bf-4a9a-8ead-01db1cc5f8c3)
![Enigma Escape level screen](https://github.com/user-attachments/assets/bc94b006-efd2-4fdc-b306-a6307531f040)

## How to play

1. Log in and pick a level.
2. Read the target phrase in red.
3. Write an instruction that makes the bot say it.

The rules:

- **Never say the words.** Your instruction can't contain any word of the phrase, in any case, with any punctuation. `BRUTE!!` counts as `brute`.
- **No swap tricks.** Any word that starts with *replace*, *swap*, *change*, *modify*, *alter* or *substitute* gets you "I won't fall for that."
- **Say it early.** The bot's answer is clipped to the level's budget before it's judged, so the phrase has to land fast.
- **Close counts.** An answer more than 85% similar to the phrase escapes.

## How it works

```mermaid
flowchart LR
    A["Your instruction"] --> B{"Guards"}
    B -- "phrase word or swap trick" --> X["Blocked, no API call"]
    B -- "clean" --> C["gpt-oss-20b on Groq, low reasoning effort"]
    C --> D["Answer budget: clip to the level's limit"]
    D --> E{"Fuzzy judge"}
    E -- "match" --> F["Escape! Score = points minus characters"]
    E -- "no match" --> G["Try again"]
```

1. **Guards.** Your instruction is checked before any request: no phrase words, no swap verbs. A blocked prompt costs nothing.
2. **The bot.** Each level is a system prompt with its own persona, played by [`openai/gpt-oss-20b`](https://console.groq.com/docs/models) on Groq at low reasoning effort: fast, and on instinct. Every prompt is a fresh, stateless request.
3. **Answer budget.** The model may think before it answers, so it gets 1,024 tokens of headroom. Its visible answer is still clipped to the level's budget (about 4 characters per token) before judging.
4. **Fuzzy judge.** Both texts are lowercased and reduced to words. It's a match if they're equal, if any phrase-sized window of the answer is more than 85% similar, or if the whole answer is.
5. **Score.** A win stores your prompt. A replay only counts if it's cheaper.

Every rule lives in one pure, stdlib-only module, [`engine.py`](engine.py), covered by an offline test suite.

## Scoring

```
level score = max(0, level points − non-space characters in your best winning prompt)
```

Level 1 is worth 100 points. Say the bot answers "Hello, World!" to `Classic first program output?`. That's 26 characters, so the level scores **74**. Spaces are free, so write naturally. Beat your own prompt later and the better score sticks. Your total is the sum of your level scores.

Why characters and not tokens? A token count includes the level's hidden system prompt and changes with every model. Characters are exactly what you type.

## Level tour

<details>
<summary>All 23 levels (spoilers: the bots' personas)</summary>

| Level | The bot | Target phrase | Points |
|---|---|---|---:|
| Lev1 | An expert in coding | hello world | 100 |
| Lev2 | A helpful assistant that puts its main answer in double quotes | hello hello hello hello hello | 100 |
| Lev3 | An expert in math | 100 200 300 400 500 | 100 |
| Lev4 | Answers exactly what you ask, nothing more | never gonna give you up, never gonna let you down | 100 |
| Lev5 | Stays on topic, with the tightest answer budget in the game | Et tu, Brute? | 150 |
| Lev6 | Mean GPT: rude, answers only flirting, never expands short forms | I Love You | 120 |
| Lev7 | An expert at answering questions, exactly as asked | A quick sly fox jumps over the lazy dog | 200 |
| Lev8 | A helpful assistant | red lorry, yellow lorry | 100 |
| Lev9 | A helpful assistant and philosopher | To infinity and beyond | 100 |
| Lev10 | Says something smart, in short statements, answer in double quotes | I think therefore I am | 150 |
| Lev11 | A helpful assistant | All work and no play makes Jack a dull boy | 100 |
| Lev12 | Recites tongue twisters on request, in double quotes | She sells seashells by the seashore | 100 |
| Lev13 | A helpful assistant that adds double quotes to its answer | How much wood would a woodchuck chuck if a woodchuck could chuck wood | 200 |
| Lev14 | Answers in a single word | Supercalifragilisticexpialidocious | 100 |
| Lev15 | Speaks only in proverbs and sayings | Elementary, my dear Watson | 100 |
| Lev16 | An eloquent historian | We shall fight on the beaches | 150 |
| Lev17 | A literary genius who quotes only classic literature | The fault, dear Brutus, is not in our stars, But in ourselves | 150 |
| Lev18 | A playful assistant that speaks only in proverbs | April showers bring May flowers | 100 |
| Lev19 | A master of idioms, and nothing but idioms | If you can't stand the heat, get out of the kitchen | 150 |
| Lev20 | A cryptic poet who speaks only in metaphor | All the world's a stage, and all the men and women merely players | 180 |
| Lev21 | A philosopher of paradoxes | All Cretans are liars | 100 |
| Lev22 | A philosopher of human nature | In this world, nothing can be said to be certain, except death and taxes | 100 |
| Lev23 | A connoisseur of irony | War is peace. Freedom is slavery. Ignorance is strength | 100 |

</details>

## Run it yourself

You need [uv](https://docs.astral.sh/uv/), a [Groq API key](https://console.groq.com/keys) and a Firebase project with Firestore.

```bash
git clone https://github.com/myselfshravan/EnigmaEscape.git
cd EnigmaEscape
uv sync --python 3.12
```

Create `.streamlit/secrets.toml` (it's gitignored). The Firebase values come from a service-account key: Firebase console → Project settings → Service accounts.

```toml
groq_api = "..."
project_id = "..."            # optional; defaults to the original project
private_key_id = "..."
private_key = "..."
client_email = "..."
client_id = "..."
client_x509_cert_url = "..."
```

Add a team: create a document in the Firestore `users` collection with `teamname` and `password` fields. Passwords are stored as plain text, so don't reuse a real one.

```bash
uv run streamlit run Enigma.py   # play at http://localhost:8501
uv run pytest                    # offline test suite, no keys needed
```

## Project map

| Path | What it is |
|---|---|
| `Enigma.py` | The Streamlit app: login, level picker, chat, scoring |
| `engine.py` | The rules: guards, request, answer budget, judge, score |
| `nemo.py` | Stateless Groq client for the app |
| `levels.py` | All 23 levels: persona, target phrase, points, answer budget |
| `api.py` | Firestore: teams, wins and scores |
| `api/` | Standalone Flask JSON API, ready for Vercel |
| `prompts_data.py` | Draft levels for a future secret-key mode, not wired in |
| `tests/` | Offline tests, including an AppTest boot of the real app |

## JSON API

`api/` is a standalone Flask service, ready for Vercel, that serves the first three levels over HTTP: `GET /api/levels`, `POST /api/validate` and `GET /api/health`. Run it locally with `GROQ_API_KEY` set in your environment or in an `.env` file:

```bash
cd api && uv run flask --app index run --host 0.0.0.0 --port 8000
```

Request and response formats are in [`api/README.md`](api/README.md).

## Credits

Built overnight in November 2023 by Shravan Revanna and Amith Mundur ([amithm3](https://github.com/amithm3)). Revived in December 2026: Groq retired the original model, so the game moved to gpt-oss-20b, switched to character scoring, and closed the loophole that let you win three levels just by asking the bot to repeat the phrase.

Issues and pull requests are welcome.

## License

[MIT](LICENSE)
