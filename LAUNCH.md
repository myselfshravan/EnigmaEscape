# Launch kit: Enigma Escape

Copy first, checklist last. Every number below comes from the code: 23 levels, 2,850 points, 85% judge threshold.

## Headlines

1. **Make the AI say it. Without saying it.**
2. **Prompt golf: 23 stubborn bots, and every character costs you a point.**
3. **Can you make a rude chatbot say "I Love You" without typing a word of it?**

## X post

> Make the AI say it. Without saying it. 🔐
>
> Enigma Escape: 23 levels, 23 bots that fight back. Make the rude one say "I Love You" without typing I, love or you. Every character costs a point.
>
> Play: https://enigma-escape-bot.streamlit.app

## LinkedIn post

> Make the AI say it. Without saying it.
>
> That's the whole game. Enigma Escape gives you a target phrase and a chatbot. Your job: get the bot to say the phrase without typing a single word of it.
>
> Three rules:
> 1. No phrase words, in any case, with any punctuation.
> 2. No swap tricks: replace, swap, change, modify, alter and substitute are banned.
> 3. Every non-space character you type costs a point.
>
> It's prompt golf, and the bots fight back:
> → Level 6 is a rude bot that only answers flirting. Make it say "I Love You".
> → Level 14 answers in a single word. Make it say "Supercalifragilisticexpialidocious".
> → Level 23 is a connoisseur of irony. Make it quote Orwell: "War is peace. Freedom is slavery. Ignorance is strength."
>
> Amith Mundur and I built it overnight in November 2023. This month I brought it back: Groq retired the original model, so it now runs on gpt-oss-20b, scores by characters instead of tokens, and three levels you could once win just by asking the bot to repeat the phrase are fixed.
>
> 23 levels. 2,850 points. Post your best score below. 👇
>
> Play: https://enigma-escape-bot.streamlit.app
> Code (MIT): https://github.com/myselfshravan/EnigmaEscape

## Show HN

**Title:** Show HN: Enigma Escape – make the AI say a phrase without typing its words

**Link:** https://enigma-escape-bot.streamlit.app

**First comment:**

> Hi HN! Enigma Escape is a small prompt-golf game. Each level shows a target phrase and a bot with a persona: a rude bot that only answers flirting, one that speaks only in proverbs, one that answers in a single word. You win when the bot says the phrase, but your instruction can't contain any of its words, and every non-space character you type costs a point.
>
> The judge is deliberately boring. The bot's answer is clipped to the level's budget, lowercased and reduced to words. It's a win on an exact match, or when any phrase-sized window of the answer (or the whole answer) is more than 85% similar by difflib's SequenceMatcher. No embeddings and no LLM-as-judge, so it's deterministic and tested offline.
>
> Why characters instead of tokens? We used to score points minus prompt_tokens. That count includes the level's hidden system prompt and the model's chat template, so every model swap silently rescored the game. Groq retiring the Llama 3.1 model we launched on forced exactly that swap, to gpt-oss-20b. Characters are exactly what you type, and no model swap can move them.
>
> The guards got fixed too. The old phrase-word check was case-sensitive, so three levels could be won by simply asking the bot to repeat the phrase. Every rule now lives in one stdlib-only module with an offline test suite.
>
> Stack: Streamlit, Groq (openai/gpt-oss-20b at low reasoning effort), Firestore for teams and scores. MIT licensed. Built overnight in 2023 with a friend, revived this month. I'd love to see your shortest winning prompts.

---

## Before you post (not part of the copy)

- [ ] Merge `showcase-polish` and push. Wait for CI to go green and for Streamlit Cloud to redeploy.
- [ ] Play one live game on Streamlit Cloud: log in, win Level 1 and check the cost line. On Level 5, "say et tu brute" must be blocked, and a real answer must not come back empty.
- [ ] Record a 20-second GIF of a win for the README and the posts.
- [ ] Update the GitHub description and topics. They still say "anyscale-endpoint" and "llama3".
- [ ] Sync or retire the Hugging Face Space. It runs a separate 2023 copy on the Anyscale endpoint, and it's asleep.
- [ ] Confirm the credit and the tag with Amith.
- [ ] Check Groq's rate limits for gpt-oss-20b on your tier before a launch spike.
