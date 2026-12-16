# Lead Triage Agent

[![CI](https://github.com/grishmaaa/lead-triage-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/grishmaaa/lead-triage-agent/actions/workflows/ci.yml)

An AI agent that reads incoming business enquiries (website forms, emails),
sorts each lead by type and priority, logs it, and drafts a reply for the
owner to review — the single most requested automation on Upwork
("website leads → CRM → email follow-up").

## How it works

```mermaid
graph LR
  A[Website form / email] -->|POST /lead| B[Triage agent]
  B --> C{{LLM classifies: type + priority}}
  C --> D[(Leads log - CSV today, Google Sheets next)]
  C --> E[Reply draft for owner review]
```

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # point it at any OpenAI-compatible endpoint
python main.py              # runs the bundled demo leads
uvicorn server:app --port 8000   # optional: webhook server
```

Try the webhook:

```bash
curl -X POST localhost:8000/lead -H 'content-type: application/json' \
  -d '{"name":"Cafe Owner","email":"owner@cafe.com","message":"We need an ordering system, what would it cost?"}'
```

## Works with any OpenAI-compatible backend

| Backend                  | Cost  | Notes                                  |
| ------------------------ | ----- | -------------------------------------- |
| local llama.cpp (default)| free  | private, works offline, great demo hook|
| OpenAI / any cloud API   | paid  | what most clients expect               |

Switching backends is a `.env` edit. Zero code changes.

## Roadmap

- [x] CLI demo + webhook server
- [ ] Google Sheets sink
- [ ] Send the reply by email after human approval
- [ ] Small eval harness (golden leads -> expected labels)

## License

MIT