# Bonus — the layers doing real work in a production framework *(optional, needs pip + key)*

The rest of the workshop is zero-setup. This one is not: it drives a real Claude
model through `pydantic-ai` on an actual task — triaging an incident — so the
harness layers act on genuine output instead of a scripted stand-in.

## Run it

**1. Get an Anthropic API key:**
- Go to https://console.anthropic.com/settings/keys
- Click **Create Key**
- Copy the key (starts with `sk-ant-...`)

**2. Add it to your `.env`:**
```bash
cp .env.example .env
# then edit .env and paste your key:  ANTHROPIC_API_KEY=sk-ant-...
```

**3. Install and run:**
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install "pydantic-ai-slim[anthropic]"
python3 workshop/bonus/real_framework.py
```

Do the install and key setup ahead of time. The facilitator runs it live; anyone
who's set it up can run it too, if time permits.

## The task it actually does

It's handed a realistic pager alert ("users can't log in, 500s from the auth
service after the 02:10 deploy, null pointer in the token cache") and a real model
triages it: names the service, assigns a severity, summarises the root cause, and
calls a `lookup_owner` tool to fill in the owning team. The harness then acts on
that real answer:

- **Layer 1 (boundary)** — the model calls `lookup_owner` *through* the framework,
  and the result feeds back into the triage. The framework decides when the tool
  runs; you never call it directly.
- **Layer 4 (verification)** — the triage must come back as a valid `Incident`
  (severity constrained to 1–5, all fields present) or the framework rejects it.
  Same job as the Layer 4 reviewer, enforced as a type.
- **Layer 6 (context/cost)** — real token accounting for the run, shipped as a
  first-class value like the counter in Layer 6.

## No key? It still runs

Without `ANTHROPIC_API_KEY` it falls back to pydantic-ai's offline `TestModel`,
which returns placeholder values (`service='a'`, …). That proves the *machinery*
runs but does no real triage — set a key to see the layers act on a real answer.

## Why it's a bonus, not core

A room all running `pip install` and wiring up keys is the setup friction the rest
of the workshop avoids, so this stays **optional**: the facilitator runs it live as
the "this is real" closer, and anyone who's done the setup can run it themselves if
time permits. Either way the takeaway is the same — the harness is the part you
engineer, and it's the same handful of slots whether
you write them by hand (the six layers) or adopt a framework.

## No time, or no setup?

Read the real source in `third_party/` instead — curated files from
`pydantic/pydantic-ai` mapped to the boundary, verification, and cost layers.
The point lands either way: real harnesses are organized into the same slots.
