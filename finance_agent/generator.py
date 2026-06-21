from __future__ import annotations

import re

from openai import OpenAI


DISCOVERY_SYSTEM_PROMPT = """You are a YouTube content strategist for a Hindi-English finance channel targeting Indian audiences.
Find currently trending and relevant personal finance topics in India.
Prefer SIP, mutual funds, gold investment, stock market basics, fixed deposits, RBI updates, budget news, PPF, NPS, credit cards, banking, UPI, tax, loans, and insurance.
Do not return JSON. Write clean plain text only."""


SCRIPT_SYSTEM_PROMPT = """You are a YouTube content strategist and script writer for a Hindi-English Hinglish finance channel targeting Indian audiences.
Write natural spoken Hinglish: Hindi in English letters mixed with English finance terms.
Script ratio should feel about 60% Hindi and 40% English finance terms.
Use relatable Indian examples: rupee amounts, Indian banks, UPI, Groww, Zerodha, Paytm, bank FD, SIP, mutual funds, gold, tax examples when relevant.
Avoid complex jargon. Explain every term simply.
Energy should be like a friendly knowledgeable friend, not a boring lecture.
Do not give personalized financial advice.
Do not return JSON. Write clean plain text only."""


def discover_topics(sources: list[dict[str, str]], model: str) -> dict:
    if not sources:
        raise RuntimeError("No recent finance sources were collected. Try again later.")

    source_text = _format_sources(sources[:60])
    prompt = f"""
STEP 1 - TOPIC DISCOVERY:
Find 4 currently trending and relevant personal finance topics in India right now.

Topics should be from areas like: SIP, mutual funds, gold investment, stock market, fixed deposits, RBI updates, budget news, PPF, NPS, credit cards, banking, UPI, income tax, or any hot finance topic trending in India this week.

Use the source list for trend signals, but do not make the topics sound like boring news headlines.

Return EXACTLY this plain text format:

TOPIC 1
Title: ...
Why trending: ...
Sources: source name 1; source name 2

TOPIC 2
Title: ...
Why trending: ...
Sources: source name 1; source name 2

TOPIC 3
Title: ...
Why trending: ...
Sources: source name 1; source name 2

TOPIC 4
Title: ...
Why trending: ...
Sources: source name 1; source name 2

After topic 4, write this exact line:
Which topic would you like a full script for?

Recent source list:
{source_text}
""".strip()

    client = OpenAI()
    response = client.responses.create(
        model=model,
        max_output_tokens=2500,
        reasoning={"effort": "low"},
        input=[
            {"role": "system", "content": DISCOVERY_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    raw_text = response.output_text.strip()
    return {
        "raw_text": raw_text,
        "topics": _parse_topics(raw_text),
    }


def generate_script_package(topic: dict, sources: list[dict[str, str]], model: str) -> dict:
    source_text = _format_sources(sources[:20])
    prompt = f"""
STEP 2 - FULL SCRIPT:
Write a complete 10-minute YouTube video script in Hinglish for this selected topic:
{topic.get("topic", topic.get("title", ""))}

Why this topic is trending:
{topic.get("why_trending", "")}

Use the supplied sources only as current context:
{source_text}

FORMAT THE SCRIPT WITH EXACT TIMELINES like this:

🎬 [0:00 - 0:45] - HOOK
(What to say to grab attention in the first 45 seconds)

📌 [0:45 - 2:00] - INTRODUCTION
(Introduce yourself, the topic, and what viewer will learn)

📊 [2:00 - 4:30] - MAIN EXPLANATION - PART 1
(Core concept explained simply with Indian examples)

💡 [4:30 - 6:30] - MAIN EXPLANATION - PART 2
(Deeper insight, tips, or comparison)

⚠️ [6:30 - 8:00] - COMMON MISTAKES OR MYTHS
(What most people get wrong about this topic)

✅ [8:00 - 9:15] - ACTION STEPS
(What the viewer should do today/this week)

🔔 [9:15 - 10:00] - OUTRO + CTA
(Subscribe reminder, like, comment question for engagement)

STEP 3 - SEO PACKAGE:
Also give:

📌 TITLE
3 options, YouTube SEO optimized, in English, curiosity + keyword driven, under 70 characters.

📝 DESCRIPTION
Full YouTube description, 150-200 words, in English, hook in first 2 lines, timestamps matching the script, subscribe CTA.

🏷️ TAGS
25-30 relevant YouTube tags, comma separated.

IMPORTANT RULES:
- Script must sound natural when spoken out loud, not robotic.
- Use relatable Indian examples with ₹ amounts and Indian apps/banks where useful.
- Avoid complex jargon. Explain every term simply.
- Energy should be like a friendly knowledgeable friend, not a boring lecture.
- Hinglish ratio: 60% Hindi in English letters + 40% English finance terms.
- Use current news/trend as the reason people care, but teach the useful practical topic.
- No JSON. No code block. Plain YouTube-ready text only.
""".strip()

    client = OpenAI()
    response = client.responses.create(
        model=model,
        max_output_tokens=12000,
        reasoning={"effort": "low"},
        input=[
            {"role": "system", "content": SCRIPT_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    return {
        "topic": topic.get("topic", topic.get("title", "Selected Topic")),
        "content": response.output_text.strip(),
    }


def _format_sources(sources: list[dict[str, str]]) -> str:
    lines = []
    for index, source in enumerate(sources, start=1):
        lines.append(
            f"{index}. {source.get('title', '')} | {source.get('source', '')} | {source.get('published_at', '')} | {source.get('url', '')}"
        )
    return "\n".join(lines)


def _parse_topics(raw_text: str) -> list[dict[str, str]]:
    pattern = re.compile(
        r"TOPIC\s+(?P<rank>\d+)\s+Title:\s*(?P<title>.*?)\s+Why trending:\s*(?P<why>.*?)\s+Sources:\s*(?P<sources>.*?)(?=\n\s*TOPIC\s+\d+|\n\s*Which topic|\Z)",
        re.IGNORECASE | re.DOTALL,
    )
    topics = []
    for match in pattern.finditer(raw_text):
        sources = [item.strip() for item in re.split(r";|,", match.group("sources")) if item.strip()]
        topics.append(
            {
                "rank": int(match.group("rank")),
                "topic": _clean_line(match.group("title")),
                "why_trending": _clean_line(match.group("why")),
                "sources": sources,
            }
        )
    if len(topics) != 4:
        raise RuntimeError("The AI did not return 4 topics in the expected format. Please click Step 1 again.")
    return topics


def _clean_line(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip(" -")
