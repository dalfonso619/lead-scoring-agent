#!/usr/bin/env python3
"""Lead scoring agent using the Anthropic API."""

import csv
import json
import os
import time
from pathlib import Path

import anthropic
from dotenv import load_dotenv

load_dotenv()

MODEL = "claude-sonnet-4-20250514"
INPUT_FILE = "leads.csv"
OUTPUT_FILE = "scored_leads.csv"
DELAY_BETWEEN_REQUESTS = 1.0  # seconds

SYSTEM_PROMPT = """You are a B2B lead scoring expert. You evaluate leads based on Ideal Customer Profile (ICP) fit.

ICP Criteria:
- IDEAL TITLES: VP/Director/Head of Marketing, Revenue Operations, Marketing Operations
- IDEAL INDUSTRIES: B2B SaaS, technology, professional services
- IDEAL COMPANY SIZE: 100–2000 employees
- POSITIVE signals in recent_activity: attended webinar, downloaded content, replied to email, visited pricing page
- NEGATIVE signals: student, agency, wrong geography, individual contributor with no budget signal

Scoring rules:
- Score 0–100 based on overall ICP fit
- Weight title and industry heavily (together ~50% of score)
- Company size matters (~20%)
- Recent activity signals matter (~30%)
- Penalize hard for strong negative signals (student, small agency, no decision-making power)

Tiers:
- Hot: 70–100
- Warm: 40–69
- Cold: 0–39

Respond ONLY with a JSON object in this exact format:
{
  "score": <integer 0-100>,
  "tier": "<Hot|Warm|Cold>",
  "rationale": "<1-2 sentences explaining the score>"
}"""


def score_lead(client: anthropic.Anthropic, lead: dict) -> dict:
    """Score a single lead using the Anthropic API."""
    lead_text = (
        f"Company: {lead['company_name']}\n"
        f"Contact: {lead['contact_name']}\n"
        f"Title: {lead['title']}\n"
        f"Industry: {lead['industry']}\n"
        f"Company Size: {lead['company_size']} employees\n"
        f"Recent Activity: {lead['recent_activity']}"
    )

    response = client.messages.create(
        model=MODEL,
        max_tokens=256,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": f"Score this lead:\n\n{lead_text}",
            }
        ],
    )

    text = response.content[0].text.strip()
    # Strip markdown code fences if present
    if text.startswith("```"):
        lines = text.splitlines()
        text = "\n".join(lines[1:-1] if lines[-1] == "```" else lines[1:])

    result = json.loads(text)

    # Validate and clamp score
    score = max(0, min(100, int(result["score"])))
    tier = result.get("tier", "")
    if tier not in ("Hot", "Warm", "Cold"):
        if score >= 70:
            tier = "Hot"
        elif score >= 40:
            tier = "Warm"
        else:
            tier = "Cold"

    return {
        "score": score,
        "tier": tier,
        "rationale": result.get("rationale", ""),
    }


def main():
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise SystemExit("Error: ANTHROPIC_API_KEY not set. Copy .env.example to .env and add your key.")

    if not Path(INPUT_FILE).exists():
        raise SystemExit(f"Error: {INPUT_FILE} not found.")

    client = anthropic.Anthropic(api_key=api_key)

    with open(INPUT_FILE, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        leads = list(reader)
        fieldnames = reader.fieldnames

    if not leads:
        raise SystemExit("No leads found in input file.")

    output_fieldnames = list(fieldnames) + ["score", "tier", "rationale"]
    scored = []
    failed = []

    print(f"Scoring {len(leads)} lead(s) using {MODEL}...\n")

    for i, lead in enumerate(leads, start=1):
        name = lead.get("contact_name", "Unknown")
        company = lead.get("company_name", "Unknown")
        print(f"[{i}/{len(leads)}] Scoring {name} at {company}...", end=" ", flush=True)

        try:
            result = score_lead(client, lead)
            row = {**lead, **result}
            scored.append(row)
            print(f"Score: {result['score']} | Tier: {result['tier']}")
        except Exception as e:
            print(f"FAILED — {e}")
            failed.append({"lead": lead, "error": str(e)})
            row = {**lead, "score": "", "tier": "", "rationale": f"ERROR: {e}"}
            scored.append(row)

        if i < len(leads):
            time.sleep(DELAY_BETWEEN_REQUESTS)

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=output_fieldnames)
        writer.writeheader()
        writer.writerows(scored)

    print(f"\nDone. Results written to {OUTPUT_FILE}")
    print(f"  Scored: {len(scored) - len(failed)}/{len(leads)}")
    if failed:
        print(f"  Failed: {len(failed)}")
        for entry in failed:
            lead = entry["lead"]
            print(f"    - {lead.get('contact_name')} at {lead.get('company_name')}: {entry['error']}")

    # Summary by tier
    tiers = {"Hot": 0, "Warm": 0, "Cold": 0}
    for row in scored:
        if row.get("tier") in tiers:
            tiers[row["tier"]] += 1
    print(f"\nTier summary: Hot={tiers['Hot']}  Warm={tiers['Warm']}  Cold={tiers['Cold']}")


if __name__ == "__main__":
    main()
