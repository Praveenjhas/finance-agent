from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

from finance_agent.config import OUTPUT_DIR, env_file_path, load_settings
from finance_agent.sources import collect_recent_finance_sources


DISCOVERY_LOOKBACK_HOURS = 168


def run_discovery() -> dict:
    settings = load_settings()
    sources = collect_recent_finance_sources(lookback_hours=DISCOVERY_LOOKBACK_HOURS, max_articles=100)

    if not settings.openai_api_key:
        raise RuntimeError(f"OPENAI_API_KEY was not found. Create {env_file_path()} and put your key there.")

    from finance_agent.generator import discover_topics

    discovery = discover_topics(sources=sources, model=settings.openai_model)
    return {
        "discovery": discovery,
        "sources": sources,
        "sources_count": len(sources),
    }


def run_script(topic: dict, sources: list[dict[str, str]]) -> dict:
    settings = load_settings()
    if not settings.openai_api_key:
        raise RuntimeError(f"OPENAI_API_KEY was not found. Create {env_file_path()} and put your key there.")

    from finance_agent.generator import generate_script_package

    focused_sources = _sources_for_topic(topic, sources)
    package = generate_script_package(topic=topic, sources=focused_sources, model=settings.openai_model)
    output_file = save_script_package(package)
    return {
        "package": package,
        "output_file": output_file,
    }


def save_script_package(package: dict) -> Path:
    OUTPUT_DIR.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    safe_topic = "".join(ch.lower() if ch.isalnum() else "-" for ch in package["topic"])[:60].strip("-")
    output_file = OUTPUT_DIR / f"{stamp}-{safe_topic}-script-package.md"
    output_file.write_text(package["content"], encoding="utf-8")
    return output_file


def _sources_for_topic(topic: dict, sources: list[dict[str, str]], limit: int = 20) -> list[dict[str, str]]:
    topic_sources = topic.get("sources", [])
    topic_source_text = " ".join(topic_sources).lower()
    topic_words = {
        word
        for word in "".join(ch.lower() if ch.isalnum() else " " for ch in topic.get("topic", "")).split()
        if len(word) > 3
    }

    matched: list[dict[str, str]] = []
    others: list[dict[str, str]] = []
    for source in sources:
        haystack = f"{source.get('title', '')} {source.get('source', '')} {source.get('url', '')}".lower()
        if source.get("url", "").lower() in topic_source_text or topic_words.intersection(haystack.split()):
            matched.append(source)
        else:
            others.append(source)

    focused = matched + others
    return focused[:limit]


def list_saved_scripts() -> list[Path]:
    OUTPUT_DIR.mkdir(exist_ok=True)
    return sorted(OUTPUT_DIR.glob("*-script-package.md"), reverse=True)


def load_saved_script(path: Path) -> dict:
    content = path.read_text(encoding="utf-8")
    return {
        "package": {
            "topic": path.stem.replace("-script-package", "").replace("-", " "),
            "content": content,
        },
        "output_file": path,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Discover finance topics for the web app.")
    parser.add_argument("--discover", action="store_true")
    args = parser.parse_args()

    if args.discover:
        result = run_discovery()
        print(result["discovery"]["raw_text"])
    else:
        print("Use the Streamlit app for topic selection and full script generation.")


if __name__ == "__main__":
    main()
