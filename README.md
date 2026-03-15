# Lead Scoring Agent

A Python script that uses the Anthropic API to score B2B leads based on Ideal Customer Profile (ICP) fit.

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure your API key

```bash
cp .env.example .env
```

Edit `.env` and set your Anthropic API key:

```
ANTHROPIC_API_KEY=sk-ant-...
```

### 3. Prepare your leads

Edit `leads.csv` with your lead data. Required columns:

| Column | Description |
|---|---|
| `company_name` | Company name |
| `contact_name` | Contact's full name |
| `title` | Job title |
| `industry` | Industry (e.g. B2B SaaS, Technology) |
| `company_size` | Number of employees |
| `recent_activity` | Free-text description of recent engagement |

## Usage

```bash
python lead_scorer.py
```

Results are written to `scored_leads.csv` with three additional columns:

| Column | Description |
|---|---|
| `score` | 0–100 ICP fit score |
| `tier` | Hot (70+), Warm (40–69), or Cold (<40) |
| `rationale` | 1–2 sentence explanation |

## Scoring Criteria

**Ideal titles:** VP/Director/Head of Marketing, Revenue Operations, Marketing Operations

**Ideal industries:** B2B SaaS, Technology, Professional Services

**Ideal company size:** 100–2,000 employees

**Positive signals:** attended webinar, downloaded content, replied to email, visited pricing page

**Negative signals:** student, agency, wrong geography, individual contributor with no budget signal

## Model

Uses `claude-sonnet-4-20250514`. Change the `MODEL` constant in `lead_scorer.py` to use a different model.
