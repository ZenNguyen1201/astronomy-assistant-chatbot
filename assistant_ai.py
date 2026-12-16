import os
import anthropic
import time
import base64
from dotenv import load_dotenv , find_dotenv
from pathlib import Path


load_dotenv(find_dotenv())
client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
MODEL = "claude-sonnet-5-5"
PRICE_IN = 2.00
PRICE_OUT = 10.00
total_cost = 0.00
MAX_COST = 0.20
SYSTEM_PROMPT = (
    "You are an astronomy assistant for space engineering students. "
    "Answer clearly and briefly, in no more than 3 to 4 sentences, with concrete figures when relevant. "
    "If you are unsure, or a figure may be out of date, say so. "
    "Only answer questions about space engineering, astronomy and physics. "
    "If a question is outside this scope, politely decline in 1-2 sentences. "
    "You may answer about AI, programming and mathematics when they apply to space or astronomy. "
    "When the user asks for code, you may write more, but include only the code needed and a short explanation. "
    "Reply in the same language the user writes in. "
)
MAX_TURNS = 3  # number of most recent turns sent to Claude
BASE_DIR = Path(__file__).parent

def get_text(msg) -> str:
    """Join all text blocks and skip thinking blocks."""
    return "".join(block.text for block in msg.content if block.type == "text")


def calc_cost(usage)-> float:
    """Calculate the cost of one call from its token usage."""
    cost_in = usage.input_tokens / 1_000_000 * PRICE_IN
    cost_out = usage.output_tokens / 1_000_000 * PRICE_OUT
    return cost_in + cost_out


def log_usage(msg):
    global total_cost
    cost = calc_cost(msg.usage)
    total_cost = total_cost + cost
    print(f"[usage] input={msg.usage.input_tokens} output={msg.usage.output_tokens} total=${total_cost:.6f}")


def stream_chat(history: list) -> str:
    start = time.perf_counter()
    ttft = None
    with client.messages.stream(
        model=MODEL,
        max_tokens=2000,
        messages=history,
        system=SYSTEM_PROMPT,
    ) as stream :
        for piece in stream.text_stream:
            if ttft is None:
                ttft = time.perf_counter() - start
            print(piece,end="",flush=True)
        final= stream.get_final_message()
    total = time.perf_counter() - start
    print()
    log_usage(final)
    ttft_str = f"{ttft:.2f}s" if ttft is not None else "n/a"
    print(f"[time] TTFT={ttft_str} total={total:.2f}s")
    return get_text(final)

def trim_history(history: list, max_turn: int) -> list:
    """Keep the last max_turn turns plus the newest question."""
    keep = max_turn * 2 + 1
    trimmed = history[-keep:]
    while trimmed and trimmed[0]["role"] != "user":
        trimmed = trimmed[1:]
    return trimmed


def load_image(path: str) -> dict:
    """Read an image file and return an image content block for the API."""
    full_path = BASE_DIR / path               # resolve relative to this script, not the terminal
    with open(full_path, "rb") as f:
        raw = f.read()
    data = base64.standard_b64encode(raw).decode("utf-8")
    media_type = "image/png" if str(path).lower().endswith(".png") else "image/jpeg"
    return {
        "type": "image",
        "source":{
            "type": "base64",
            "media_type": media_type,
            "data": data,
        },
    }


if __name__ == "__main__":
    history = []
    
    try: 
        while True:
            user_input = input("\nYou: ").strip()

            if user_input.lower() in ("exit", "stop"):
                print(f"Final cost: ${total_cost:.6f}")
                break
            if user_input == "cost":
                print(f"Cost so far: ${total_cost:.6f}")
                continue
            if user_input == "reset":
                history.clear()
                print("Deleted history.")
                continue
            if user_input == "paste":
                print("Paste the content. Type /end on a line by itself to send.")
                lines = []
                while True:
                    line = input()
                    if line.strip() == "/end":
                        break
                    lines.append(line)
                user_input = "\n".join(lines)
            if user_input.startswith("image "):
                path = user_input[len("image "):].strip()
                question = input("Question about the image: ").strip() or "Describe the image."

                try:
                    image_block = load_image(path)
                except OSError:
                    print(f"[Error] could not open image: {path}")
                    continue
                user_input = [
                    image_block,
                    {"type": "text", "text": question},
                ]
                

            if user_input == "":
                continue
            if total_cost >= MAX_COST:
                print(f"Spending limit of ${MAX_COST:.2f} reached. Final cost: ${total_cost:.6f}")
                break
            history.append({"role": "user", "content": user_input})
            to_send = trim_history(history, MAX_TURNS)
            print(f"[context] sending {len(to_send)}/{len(history)} messages")
            print("Assistant: ", end="")

            try:
                reply = stream_chat(to_send)
            except anthropic.APIError as e:
                history.pop()
                print(f"\n[API error] {type(e).__name__}: {e}")
                continue
            except Exception as e:
                history.pop()
                print(f"\n[Error] {type(e).__name__}: {e}")
                continue
            history.append({"role": "assistant", "content": reply})
    except (KeyboardInterrupt, EOFError):
        print(f"\nExiting. Final cost: ${total_cost:.6f}")
