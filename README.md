# Astronomy Assistant Chatbot

A command-line assistant that answers questions about astronomy and space engineering, built on the Anthropic Claude API. It streams answers, keeps a short conversation memory, accepts images, and tracks the token cost of every call with a hard spending cap.

I built it while teaching myself how LLM applications work: what the API actually receives on each call, what that costs, and how to measure whether a prompt change helps.

## Example session

A real session with the current code: a factual question, a satellite image of a typhoon (a NASA image saved locally in `images/`, not included in the repo), an off-topic question that the assistant declines, and the `cost` command. The text is copied from the terminal; only long lines are re-wrapped to fit.

![Example terminal session: a factual question, a satellite image, an off-topic question that is declined, and the cost command](demo.svg)

## Features

- **Streaming answers** with time-to-first-token (TTFT) and total time logged for every reply.
- **Multi-turn memory with a sliding window**: only the last 3 turns plus the new question are sent, so input tokens stop growing with conversation length.
- **Cost tracking**: input and output tokens are logged per call, the running cost is printed, and the session stops at a spending cap (`MAX_COST`).
- **Error handling per turn**: an API or network error is reported and the failed question is removed from history, so the session keeps running. Tested by switching off Wi-Fi mid-session.
- **Image input**: `image <path>` sends a picture (for example a satellite photo) together with a question, as a base64 content block.
- **Scoped system prompt**: answers astronomy, space-engineering and physics questions in 3–4 sentences, says when figures may be outdated, and politely declines off-topic requests.

## Commands

| Command | What it does |
|---|---|
| any text | Ask a question |
| `image <path>` | Ask about an image (JPG or PNG); you are then prompted for the question |
| `paste` … `/end` | Send a multi-line block (for example code) |
| `cost` | Show the running cost |
| `reset` | Clear the conversation history |
| `exit` / `stop` / Ctrl+C | Quit and print the total cost |

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then put your own API key in .env
python assistant_ai.py
```

`PRICE_IN` and `PRICE_OUT` at the top of `assistant_ai.py` are the per-million-token prices used for the cost estimate. Set them to the current prices of the model you use.

## What I measured

The measurements below were made with the original Vietnamese version of the system prompt. The prompt in this repository is an English translation with the same rules, plus an instruction to reply in the user's language.

**Prompt length constraint.** Adding "no more than 3–4 sentences" to the system prompt cut output tokens on the same question from 694 to 539 (about 22% fewer).

**Behaviour check (5 prompts).** All five behaved as intended, including a polite refusal for the off-topic question:

| Prompt | Result |
|---|---|
| A question about LLMs | Pass |
| Analysing a galaxy image | Pass |
| C code for an orbit simulation | Pass |
| Integrating an orbit numerically | Pass |
| How to cook pho (off-topic) | Pass: politely declined |

**Cost of conversation history.** After a long pasted code block, input tokens per call jumped from 298 to 1,669, which is why the sliding window exists.

**Cost of images.** An image stays in the history and is billed again on every later turn: a plain-text follow-up question still cost about 2,200 input tokens. Clearing history (`reset`) after image questions avoids this.

## What I learned

- The API has no memory: the "conversation" is the list of messages my code re-sends on every call, and that list is what you pay for.
- The system prompt is invisible on screen but is sent and billed on every turn.
- A specific instruction with a reason ("3–4 sentences") is easier to verify than a vague one ("be concise").
- Code an LLM writes is not trusted until it runs: I checked the orbit-simulation code it produced against a physical law (specific orbital energy should stay constant).
- A file path in Python is resolved from the terminal's current folder, not the script's, so the script builds image paths from its own location.

## Files

- `assistant_ai.py`: the assistant
- `requirements.txt`: dependencies
- `.env.example`: the environment variable to set (no real key)
- `demo.svg`: the example session shown above
