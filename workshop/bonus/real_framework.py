"""BONUS (optional) -- the layers doing REAL work in a production framework.

The rest of the workshop is zero-setup. This one is not: it drives a real Claude
model through pydantic-ai so the harness layers act on genuine output -- a real
incident triage, a real tool call whose result is used, real tokens spent.

Two modes:
  * ANTHROPIC_API_KEY set  -> real model: it actually triages the incident, the
                              framework validates the real answer, real cost.
  * no key                 -> falls back to pydantic-ai's offline TestModel, which
                              only proves the machinery runs (placeholder output).

SETUP (facilitator, before the session -- not required for the core workshop):
    python3 -m venv .venv && . .venv/bin/activate
    pip install "pydantic-ai-slim[anthropic]"
    cp .env.example .env         # then paste your key from console.anthropic.com/settings/keys
    python3 workshop/bonus/real_framework.py

What the harness does to the model's output, mapped to the workshop:
    Layer 1 (boundary)     : the agent calls the lookup_owner tool THROUGH the
                             framework, and its result feeds the next step.
    Layer 4 (verification) : the triage must come back as a valid Incident, or the
                             framework rejects it -- verify, don't trust.
    Layer 6 (context/cost) : real token/cost accounting for the run.
"""
import os
import sys

os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
os.environ.setdefault("PYDANTIC_AI_NO_VERSION_CHECK", "1")


def _load_dotenv():
    """Load KEY=value lines from a .env at the repo root, if present.
    Dependency-free so the only install is pydantic-ai itself."""
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    path = os.path.join(root, ".env")
    if not os.path.exists(path):
        return
    for line in open(path):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        os.environ.setdefault(key.strip(), val.strip())


_load_dotenv()

try:
    from pydantic import BaseModel, Field
    from pydantic_ai import Agent, RunContext
    from pydantic_ai.models.test import TestModel
except ModuleNotFoundError:
    sys.exit(
        "This bonus needs pydantic-ai (the one non-zero-setup module).\n"
        "  python3 -m venv .venv && . .venv/bin/activate\n"
        '  pip install "pydantic-ai-slim[anthropic]"\n'
        "  cp .env.example .env   # then paste your key from console.anthropic.com\n"
        "  python3 workshop/bonus/real_framework.py"
    )

MODEL = "claude-sonnet-5-5"   # the real model used when a key is present


def real_model():
    """Build the Anthropic model. If ANTHROPIC_BASE_URL is set (e.g. a local
    LLM proxy), route through it; otherwise hit the API directly."""
    from pydantic_ai.models.anthropic import AnthropicModel
    from pydantic_ai.providers.anthropic import AnthropicProvider

    base_url = os.environ.get("ANTHROPIC_BASE_URL")
    key = os.environ["ANTHROPIC_API_KEY"]
    provider = (AnthropicProvider(api_key=key, base_url=base_url) if base_url
                else AnthropicProvider(api_key=key))
    return AnthropicModel(MODEL, provider=provider)


# --- Layer 4: the shape the framework forces the model's answer into ----------
class Incident(BaseModel):
    service: str = Field(description="the affected service")
    severity: int = Field(ge=1, le=5, description="1=minor, 5=critical")
    summary: str = Field(description="one-line root-cause summary")
    owner: str = Field(description="team that owns the service (from the tool)")


# a small knowledge base the tool reads -- the agent must CALL the tool to fill `owner`
OWNERS = {"auth": "identity-team", "billing": "payments-team", "search": "discovery-team"}


def build_agent(model):
    agent = Agent(
        model,
        output_type=Incident,
        retries=3,   # Layer 4 in action: if the output fails validation, the framework
                     # feeds the error back and lets the model correct itself, up to 3x.
        system_prompt=(
            "You triage production incidents. Identify the affected service, assign a "
            "severity 1-5, summarise the likely root cause, and call lookup_owner to "
            "fill in the owning team. Return a structured Incident."
        ),
    )

    @agent.tool
    def lookup_owner(ctx: RunContext[None], service: str) -> str:
        """Return the team that owns a service. The agent must call this."""
        return OWNERS.get(service, "unknown-team")

    return agent


INCIDENT_REPORT = (
    "Pager alert: users can't log in. 500s from the auth service since 02:14 UTC, "
    "spiking after the 02:10 deploy. Error logs show a null pointer in the token cache."
)


if __name__ == "__main__":
    have_key = bool(os.environ.get("ANTHROPIC_API_KEY"))
    model = real_model() if have_key else TestModel()
    mode = "REAL model (actual triage)" if have_key else "TestModel (offline -- plumbing only, placeholder output)"
    print(f"=== pydantic-ai running: {mode} ===\n")
    print(f"incident report in:\n  {INCIDENT_REPORT}\n")

    agent = build_agent(model)
    try:
        result = agent.run_sync(INCIDENT_REPORT)
    except ImportError:
        sys.exit('Real model needs the anthropic extra: pip install "pydantic-ai-slim[anthropic]"')
    except Exception as e:  # bad/expired key, network, etc. -- stay friendly, no traceback
        sys.exit(f"Real-model run failed ({type(e).__name__}): {e}\n"
                 "Check ANTHROPIC_API_KEY, or unset it to run the offline TestModel fallback.")
    inc = result.output

    print("Layer 4 -- validated triage (must be a well-formed Incident):")
    print(f"    service : {inc.service}")
    print(f"    severity: {inc.severity}  (schema forced 1-5)")
    print(f"    summary : {inc.summary}")
    print(f"    owner   : {inc.owner}   <- filled via the tool (Layer 1)")

    calls = [p.tool_name for m in result.all_messages() for p in m.parts
             if type(p).__name__ == "ToolCallPart"]
    print(f"\nLayer 1 -- tool calls the framework routed: {calls}")
    print(f"Layer 6 -- real usage this run: {result.usage}")

    if not have_key:
        print("\n(no ANTHROPIC_API_KEY -> TestModel gave placeholder values. Set a key to see real triage.)")
