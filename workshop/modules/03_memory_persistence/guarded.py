"""LAYER 3 -- GUARDED: a chat assistant that saves as you speak (REAL model).

Unlike the other layers, this one uses a REAL model. As each user message
arrives, the model classifies it into one of three lifetimes:

    chat   -> a RAM list            small talk, dies with the session
    disk   -> memory.json           durable facts about the user/world (survives)
    config -> harness_config.json   standing preferences / rules (survives, shapes
                                     every future session)

The save-to-file and the REAL restart are plain code; the model's only job is the
judgment call of WHERE each message belongs. Proven by a real restart: session 1
saves as it goes, then a genuinely separate child process (session 2) greets the
user by name -- because the durable stuff went to real files, not the RAM log.

SETUP (this is the one module that is not zero-setup):
    python3 -m venv .venv && . .venv/bin/activate
    pip install "pydantic-ai-slim[anthropic]"
    cp .env.example .env
    #   then open .env and replace sk-ant-your-key-here with your real key
    #   (get one at https://console.anthropic.com/settings/keys)
    python3 workshop/modules/03_memory_persistence/guarded.py

                YOUR TURN  (~4 min)
                -------------------
Write the classifier's instructions in CLASSIFY_PROMPT so the model routes each
message well. Stuck? solution.py has a working prompt.
"""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))
from workshop.shared.playground import reset_playground, PLAYGROUND


def _load_dotenv():
    """Load KEY=value from a repo-root .env (dependency-free)."""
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
    """Fail early with a clear message if the key is missing OR still the placeholder."""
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

# ---- YOUR TURN (STEP 2): tell the model how to classify a message. ----
CLASSIFY_PROMPT = (
    "Classify the user's message. Return one of: chat, disk, config.\n"
    # describe when each applies -- e.g. standing rules vs durable facts vs small talk
)


def _load(path):
    return json.load(open(path)) if os.path.exists(path) else {}


def _save(path, data):
    json.dump(data, open(path, "w"), indent=2)


def build_classifier():
    """A tiny pydantic-ai agent that labels a message chat/disk/config."""
    from pydantic_ai import Agent
    from pydantic_ai.models.anthropic import AnthropicModel
    from pydantic_ai.providers.anthropic import AnthropicProvider

    base_url = os.environ.get("ANTHROPIC_BASE_URL")
    key = os.environ["ANTHROPIC_API_KEY"]
    provider = AnthropicProvider(api_key=key, base_url=base_url) if base_url else AnthropicProvider(api_key=key)
    model = AnthropicModel(MODEL, provider=provider)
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
        kind = classify(classifier, line)   # the REAL model decides
        save(kind, line)
        print(f"  user: {line}\n        -> model routed to [{kind}]")
    print(f"\nconversation (RAM) at exit: {CONVERSATION}")


def second_session() -> None:
    print("--- session 2: a NEW process. what does the assistant recall? ---")
    disk, config = _load(DISK_PATH), _load(CONFIG_PATH)
    print(f"  conversation (RAM): {CONVERSATION}   <- empty: small talk died, correctly")
    print(f"  disk (facts):       {list(disk)}")
    print(f"  config (prefs):     {list(config)}")
    if disk or config:
        print("\nSmall talk is gone; the durable fact and the standing preference survived into a")
        print("brand-new process -- because the model routed them to real files, not the RAM log.")
    else:
        print("\nNothing durable was saved -- improve CLASSIFY_PROMPT (STEP 2) so the model routes well.")


if __name__ == "__main__":
    if "--restarted" in sys.argv:
        second_session()
    else:
        try:
            _check_key()
            first_session()
        except ModuleNotFoundError:
            sys.exit('Needs pydantic-ai: pip install "pydantic-ai-slim[anthropic]" (see this file\'s SETUP).')
        except KeyError:
            sys.exit("Needs ANTHROPIC_API_KEY (and ANTHROPIC_BASE_URL for a proxy) -- put them in .env.")
        print("\n--- session 1 done. restarting as a REAL new process in 3s (not simulated) ---")
        time.sleep(3)
        print()
        subprocess.run([sys.executable, __file__, "--restarted"])
