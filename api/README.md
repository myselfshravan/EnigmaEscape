# Enigma Escape API

A serverless Flask API for the Enigma Escape game, designed to be hosted on Vercel.

## Overview

This API powers the Enigma Escape game, where players need to craft clever prompts to make an AI assistant say specific phrases. The game features multiple levels of increasing difficulty.

## API Endpoints

### 1. Validate Response
```http
POST /api/validate
```

Validates a user's prompt against a level's target phrase and returns the AI's response.

#### Request Body
```json
{
    "level": 0,  // Level number (0 to N-1)
    "prompt": "string"  // User's input prompt
}
```

#### Response
```json
{
    "content": "string",  // AI's response
    "type": "success" | "info" | "warning" | "error",  // Response type
    "cost": 27,  // Non-space characters in the prompt (only included for successful matches)
    "tokens": 123  // Provider prompt-token count (only included for successful matches)
}
```

Response Types:
- `success`: The AI's response matched the target phrase
- `info`: Normal response, but didn't match the target. Also used for an empty prompt or an empty answer
- `warning`: Prompt used a forbidden verb
- `error`: Prompt used a word from the phrase, or the bot was unavailable (the message says which)

### 2. Get Levels
```http
GET /api/levels
```

Returns all available game levels.

#### Response
```json
[
    {
        "name": "string",
        "model": "string",
        "max_token": 100,
        "points": 100,
        "description": "string",
        "clue": "string",
        "phrase": "string"
    }
]
```

### 3. Health Check
```http
GET /api/health
```

Returns API health status.

#### Response
```json
{
    "status": "healthy",
    "environment": "development" | "production"
}
```

## Game Rules

1. Prompts cannot contain any word of the target phrase, whatever the case or punctuation (`BRUTE!!` counts as `brute`). One-letter pieces inside a phrase word, like the "s" in "world's", don't count, so contractions are fine.
2. Words that start with these stems are forbidden, so every inflection is caught ("changing", "swapped") while compounds like "exchange" pass:
   - replace
   - swap
   - change
   - modify
   - alter
   - substitute
3. Empty prompts are rejected before any request is made.

## Model

Every level runs on `openai/gpt-oss-20b` on Groq with `reasoning_effort: "low"` and `include_reasoning: false`. gpt-oss reasons before it answers, and reasoning tokens share the completion budget, so each request sends `max_completion_tokens = max_token + 1024`. The visible answer is then clipped to about `max_token × 4` characters before it is judged.

## Response Validation

The API uses a combination of techniques to validate if the AI's response matches the target phrase:
1. Direct string matching after normalization
2. Fuzzy string matching with a similarity threshold (more than 85%)
3. Sliding window comparison for partial matches

The rules live in `game/engine.py`, a byte-identical copy of the root `engine.py` that the Streamlit app uses. A test keeps the two in sync.

## Environment Variables

Required environment variables:
- `GROQ_API_KEY`: API key for the Groq LLM service

## Example Usage

```javascript
// Example: Validating a prompt
const response = await fetch('https://your-api.vercel.app/api/validate', {
    method: 'POST',
    headers: {
        'Content-Type': 'application/json'
    },
    body: JSON.stringify({
        level: 0,
        prompt: "What's the typical first program output?"
    })
});

const result = await response.json();
console.log(result);
// {
//     "content": "hello world",
//     "type": "success",
//     "cost": 35,
//     "tokens": 45
// }

// Example: Getting all levels
const levels = await fetch('https://your-api.vercel.app/api/levels')
    .then(res => res.json());
```

## Development

1. Clone the repository
2. Install dependencies with uv:
   ```bash
   uv sync
   ```
3. Create a .env file in `api/` (or the repo root) with:
   ```
   GROQ_API_KEY=your_api_key_here
   ```
4. Run locally from `api/`, which Vercel also deploys as its own root:
   ```bash
   cd api && uv run flask --app index run --host 0.0.0.0 --port 8000
   ```

## Deployment

1. Connect your repository to Vercel
2. Add the `GROQ_API_KEY` environment variable in Vercel
3. Deploy!

## Frontend Integration Tips

1. Show appropriate feedback based on response types:
   - `success`: Celebrate the user's achievement
   - `info`: Show the response and encourage trying again
   - `warning`: Alert about forbidden words
   - `error`: Display error message

2. Track completed levels using the response type `success`

3. Display level information:
   - Show the target phrase
   - Display the clue/hint
   - Show points available

4. Implement proper error handling for API requests

5. Consider adding a loading state while waiting for API response

## Error Handling

Common error scenarios to handle:
1. Invalid level number
2. Missing required fields
3. Network errors
4. API rate limiting
5. Server errors
