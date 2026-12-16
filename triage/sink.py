"""Persistence. CSV for now; the Google Sheets upgrade slots in behind
the same two functions without touching the rest of the code."""
import csv
from datetime import datetime, timezone
from pathlib import Path

from .config import settings

COLUMNS = ["timestamp", "lead_type", "priority", "summary"]


def append_lead(lead: dict) -> Path:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    path = settings.data_dir / "leads.csv"
    is_new = not path.exists()
    with path.open("a", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        if is_new:
            writer.writeheader()
        writer.writerow(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "lead_type": lead.get("lead_type", ""),
                "priority": lead.get("priority", ""),
                "summary": lead.get("summary", ""),
            }
        )
    return path


def write_reply(lead: dict) -> Path:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    path = settings.data_dir / "replies" / f"{stamp}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"# Reply draft - {lead.get('lead_type')} / {lead.get('priority')}\n\n"
        f"{lead.get('reply_draft', '')}\n",
        encoding="utf-8",
    )
    return path