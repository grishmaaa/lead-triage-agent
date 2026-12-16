"""CLI demo: triage every sample lead, log it, draft a reply."""
import json
import sys
from pathlib import Path

from triage.sink import append_lead, write_reply
from triage.triage import triage_lead


def main() -> int:
    samples = Path(sys.argv[1] if len(sys.argv) > 1 else "demo/sample_leads.json")
    leads = json.loads(samples.read_text(encoding="utf-8"))
    for i, lead in enumerate(leads, 1):
        print(f"\n--- lead {i} ({lead.get('source', 'demo')}) ---")
        print(lead["text"][:160])
        result = triage_lead(lead["text"])
        print(f"type={result['lead_type']}  priority={result['priority']}")
        print(f"summary: {result['summary']}")
        append_lead(result)
        write_reply(result)
        print(f"reply draft: {result['reply_draft'][:100]}...")
    print("\nDone. See data/leads.csv and data/replies/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())