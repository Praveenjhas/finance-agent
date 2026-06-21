# Finance YouTube Script Agent

A local web app for a Hindi-English finance channel. It first finds 4 trending India personal-finance topics, then you choose one topic and generate a full 10-minute Hinglish YouTube script with SEO.

## What It Does

- Step 1 discovers 4 trending personal finance topics in India.
- Topics can include SIP, mutual funds, gold, stock market, FD, RBI, budget, PPF, NPS, credit cards, banking, UPI, tax, and loans.
- You choose one topic.
- Step 2 generates a complete 10-minute Roman Hinglish script with exact timestamps.
- Step 3 generates 3 SEO titles, a YouTube description, and 25-30 tags.
- Finished scripts are saved in `outputs/`, so you can reopen them without using tokens again.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `.env` and add your OpenAI API key:

```env
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-5.5
```

## Run The Web App

```bash
streamlit run app.py
```

Streamlit will open a local webpage. Click **Step 1: Find Trending Topics**, choose a topic, then click **Step 2: Generate Full Script + SEO**.

## Optional CLI

```powershell
python -m finance_agent.main --discover
```
