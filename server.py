"""Webhook endpoint a website contact form can post to."""
from fastapi import FastAPI
from pydantic import BaseModel

from triage.sink import append_lead, write_reply
from triage.triage import triage_lead

app = FastAPI(title="Lead Triage Agent", version="0.1.0")


class LeadIn(BaseModel):
    name: str = ""
    email: str = ""
    message: str


@app.post("/lead")
def receive_lead(lead: LeadIn):
    text = f"From: {lead.name} <{lead.email}>\n{lead.message}".strip()
    result = triage_lead(text)
    append_lead(result)
    write_reply(result)
    return result