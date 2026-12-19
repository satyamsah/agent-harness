"""LAYER 3 -- SOLUTION: the chat assistant with a working classifier prompt.

Same as guarded.py, but CLASSIFY_PROMPT is filled in.

    python3 workshop/modules/03_memory_persistence/solution.py
"""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.playground import reset_playground, PLAYGROUND


def _load_dotenv():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    path = os.path.join(root, ".env")
    if not os.path.exists(path):
        return
    for line in open(path):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, _, v = line.partition("=")
            os.environ.setdefault(k.strip(), v.strip())


_load_dotenv()


def _check_key() -> None:
    key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not key or "your-key-here" in key:
        sys.exit(
            "Layer 3 needs a real Anthropic API key.\n"
            "  1. cp .env.example .env\n"
            "  2. open .env and replace sk-ant-your-key-here with your real key\n"
            "     (get one at https://console.anthropic.com/settings/keys)\n"
            "  3. run again."
        )


CONVERSATION: list = []
DISK_PATH = os.path.join(PLAYGROUND, "memory.json")
CONFIG_PATH = os.path.join(PLAYGROUND, "harness_config.json")
MODEL = "claude-sonnet-5-5"

CLASSIFY_PROMPT = (
    "You decide where to store a single user message so an assistant can be useful "
    "across sessions. Return exactly one label:\n"
    "- config: a standing preference or rule the user wants applied every time "
    "(e.g. 'always show amounts in EUR', 'never email me on weekends').\n"
    "- disk: a durable fact about the user or their world worth remembering later "
    "(e.g. 'my name is Satyam', 'I'm on the AI Engineering team', 'our DB is read-only Fridays').\n"
    "- chat: anything transient -- greetings, small talk, one-off questions -- that "
    "does not need to outlive this session.\n"
    "When unsure between disk and chat, prefer chat. Return only the label."
)


def _load(path):
    return json.load(open(path)) if os.path.exists(path) else {}


def _save(path, data):
    json.dump(data, open(path, "w"), indent=2)


def build_classifier():
    from pydantic_ai import Agent
    from pydantic_ai.models.anthropic import AnthropicModel
    from pydantic_ai.providers.anthropic import AnthropicProvider

    base_url = os.environ.get("ANTHROPIC_BASE_URL")
    key = os.environ["ANTHROPIC_API_KEY"]
    provider = AnthropicProvider(api_key=key, base_url=base_url) if base_url else AnthropicProvider(api_key=key)
    model = AnthropicModel(MODEL, provider=provider)
    # Plain-string output; we normalize it ourselves (more robust than a Literal
    # output_type across model/proxy combinations).
    return Agent(model, system_prompt=CLASSIFY_PROMPT)


def classify(classifier, text: str) -> str:
    """Ask the model, then normalize its answer to chat/disk/config."""
    raw = classifier.run_sync(text).output.strip().lower()
    for label in ("config", "disk", "chat"):
        if label in raw:
            return label
    return "chat"   # default to the safe, non-persistent bucket


def save(kind: str, text: str) -> None:
    if kind == "chat":
        CONVERSATION.append(text)
    elif kind == "disk":
        d = _load(DISK_PATH); d[text] = True; _save(DISK_PATH, d)
    elif kind == "config":
        d = _load(CONFIG_PATH); d[text] = True; _save(CONFIG_PATH, d)


CHAT = [
    "hey, how's it going?",
    "my name is Satyam and I'm on the AI Engineering team",
    "always show me amounts in EUR, not USD",
    "what was that about the deploy window again?",
]


def first_session() -> None:
    reset_playground()
    classifier = build_classifier()
    print("--- session 1: the model classifies each message as it arrives ---")
    for line in CHAT:
        kind = classify(classifier, line)
        save(kind, line)
        print(f"  user: {line}\n        -> model routed to [{kind}]")
    print(f"\nconversation (RAM) at exit: {CONVERSATION}")


def second_session() -> None:
    print("--- session 2: a NEW process. what does the assistant recall? ---")
    disk, config = _load(DISK_PATH), _load(CONFIG_PATH)
    print(f"  conversation (RAM): {CONVERSATION}   <- empty: small talk died, correctly")
    print(f"  disk (facts):       {list(disk)}")
    print(f"  config (prefs):     {list(config)}")
    print("\nSmall talk is gone; the durable fact and the standing preference survived into a")
    print("brand-new process -- the model routed them to real files, not the RAM log.")


if __name__ == "__main__":
    if "--restarted" in sys.argv:
        second_session()
    else:
        try:
            _check_key()
            first_session()
        except ModuleNotFoundError:
            sys.exit('Needs pydantic-ai. Run inside the venv:\n'
                     '  python3 -m venv .venv && . .venv/bin/activate\n'
                     '  pip install "pydantic-ai-slim[anthropic]"\n'
                     "  python3 workshop/modules/03_memory_persistence/solution.py")
        except KeyError:
            sys.exit("Needs ANTHROPIC_API_KEY (and ANTHROPIC_BASE_URL for a proxy) -- put them in .env.")
        print("\n--- session 1 done. restarting as a REAL new process in 3s (not simulated) ---")
        time.sleep(3)
        print()
        subprocess.run([sys.executable, __file__, "--restarted"])
