#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_OUTPUT_DIR = ROOT / "generated" / "comic-series"


@dataclass
class Article:
    index: int
    title: str
    path: Path
    body: str


@dataclass
class Episode:
    index: int
    title: str
    source: str
    concept: str
    analogy: str
    boundary: str
    summary: str
    prompt: str
    panels: List[dict]


def ask(question: str, default: str | None = None) -> str:
    suffix = f" [{default}]" if default else ""
    value = input(f"{question}{suffix}: ").strip()
    return value or (default or "")


def natural_key(path: Path):
    m = re.match(r".*?(\d+)", path.stem)
    return (int(m.group(1)) if m else 9999, path.name)


def read_articles(source_dir: Path) -> List[Article]:
    paths = sorted([p for p in source_dir.glob("*.md") if p.is_file()], key=natural_key)
    articles: List[Article] = []
    for i, path in enumerate(paths, start=1):
        body = path.read_text(encoding="utf-8")
        title = next((line.lstrip("# ").strip() for line in body.splitlines() if line.strip()), path.stem)
        articles.append(Article(index=i, title=title, path=path, body=body))
    return articles


def sentence_snippet(text: str, limit: int = 90) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip("，。！？；、 ") + "…"


def first_nonempty(lines: List[str], default: str = "") -> str:
    for line in lines:
        line = line.strip()
        if line:
            return line
    return default


def build_story_bible(config: dict) -> dict:
    return {
        "series_name": config["series_name"],
        "source_type": config["source_type"],
        "main_character": config["main_character"],
        "assistant_character": config["assistant_character"],
        "style": config["style"],
        "voice": config["voice"],
        "ban_list": config["ban_list"],
        "episode_rhythm": config["episode_rhythm"],
    }


def extract_concept(article: Article, fallback: str) -> str:
    patterns = [
        r"今天我们来学一个很重要的词：\s*\*\*(.+?)\*\*",
        r"今天我们来认识一个很重要的词：\s*\*\*(.+?)\*\*",
        r"今天我们来讲：\s*\*\*(.+?)\*\*",
        r"今天我们来学一个关键词：\s*\*\*(.+?)\*\*",
        r"今天先认识一个很重要的词：\s*\*\*(.+?)\*\*",
    ]
    for pattern in patterns:
        m = re.search(pattern, article.body, flags=re.S)
        if m:
            return sentence_snippet(m.group(1), 36)
    return fallback


def extract_analogy(article: Article, concept: str, fallback: str) -> str:
    patterns = [
        r"你可以先简单理解成：\s*\n+\s*\*\*(.+?)\*\*",
        r"你可以先简单理解成：\s*\n+\s*(.+?)(?=\n\n|所以|今天|但|$)",
        r"先简单理解成：\s*\n+\s*\*\*(.+?)\*\*",
    ]
    for pattern in patterns:
        m = re.search(pattern, article.body, flags=re.S)
        if m:
            return sentence_snippet(m.group(1), 84)
    return fallback.format(concept=concept)


def extract_boundary(article: Article, concept: str, fallback: str) -> str:
    patterns = [
        r"但这里有一个非常重要的点：\s*\n+\s*\*\*(.+?)\*\*",
        r"但今天我最想记住的，\s*不是某个固定模板。\s*\n+\s*而是这句话：\s*\n+\s*\*\*(.+?)\*\*",
    ]
    for pattern in patterns:
        m = re.search(pattern, article.body, flags=re.S)
        if m:
            return sentence_snippet(m.group(1), 84)
    return fallback.format(concept=concept)


def build_episode(article: Article, config: dict) -> Episode:
    source_tag = config["source_label"]
    concept = extract_concept(article, config["concept_fallback"])
    analogy = extract_analogy(article, concept, config["analogy_fallback"])
    boundary = extract_boundary(article, concept, config["boundary_fallback"])
    summary = sentence_snippet(
        config["summary_template"].format(concept=concept, boundary=boundary),
        96,
    )
    prompt = config["prompt_template"].format(
        title=article.title,
        concept=concept,
        analogy=analogy,
        boundary=boundary,
    )
    panels = [
        {"panel": 1, "scene": config["panel_1_scene"], "text": article.title},
        {"panel": 2, "scene": config["panel_2_scene"], "text": analogy},
        {"panel": 3, "scene": config["panel_3_scene"], "text": boundary},
        {"panel": 4, "scene": config["panel_4_scene"], "text": config["panel_4_text"].format(concept=concept)},
        {"panel": 5, "scene": config["panel_5_scene"], "text": summary},
        {"panel": 6, "scene": config["panel_6_scene"], "text": config["panel_6_text"].format(concept=concept)},
    ]
    return Episode(
        index=article.index,
        title=article.title,
        source=source_tag,
        concept=concept,
        analogy=analogy,
        boundary=boundary,
        summary=summary,
        prompt=prompt,
        panels=panels,
    )


def render_episode_md(article: Article, episode: Episode) -> str:
    panels_md = "\n\n".join(
        [
            f"### 第 {panel['panel']} 格\n"
            f"- 画面：{panel['scene']}\n"
            f"- 文字：{panel['text']}"
            for panel in episode.panels
        ]
    )
    return f"""# EP {episode.index:02d}｜{episode.title}

**来源：**[{article.path.name}]({article.path.as_posix()})

## 本集概要

- 核心概念：{episode.concept}
- 一句话理解：{episode.summary}
- 生活化理解：{episode.analogy}
- 边界提醒：{episode.boundary}

## 分镜

{panels_md}

## 可复制 Prompt

{episode.prompt}
"""


def build_index(episodes: List[Episode], config: dict) -> str:
    lines = ["# Comic Series Index", ""]
    lines.append("## Series Bible")
    lines.append("")
    lines.append(f"- Series: {config['series_name']}")
    lines.append(f"- Source: {config['source_type']}")
    lines.append(f"- Rhythm: {config['episode_rhythm']}")
    lines.append("")
    lines.append("## Episodes")
    lines.append("")
    for ep in episodes:
        lines.append(f"- [EP {ep.index:02d}｜{ep.title}](episodes/ep-{ep.index:02d}.md)")
    return "\n".join(lines) + "\n"


def build_manifest(articles: List[Article], episodes: List[Episode], bible: dict, config: dict) -> dict:
    return {
        "config": config,
        "story_bible": bible,
        "article_count": len(articles),
        "episode_count": len(episodes),
        "episodes": [asdict(ep) for ep in episodes],
    }


def write_outputs(output_dir: Path, articles: List[Article], episodes: List[Episode], bible: dict, config: dict) -> None:
    episode_dir = output_dir / "episodes"
    prompt_dir = output_dir / "prompts"
    qa_dir = output_dir / "qa"
    episode_dir.mkdir(parents=True, exist_ok=True)
    prompt_dir.mkdir(parents=True, exist_ok=True)
    qa_dir.mkdir(parents=True, exist_ok=True)

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "series_bible.json").write_text(json.dumps(bible, ensure_ascii=False, indent=2), encoding="utf-8")
    (output_dir / "manifest.json").write_text(
        json.dumps(build_manifest(articles, episodes, bible, config), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (output_dir / "index.md").write_text(build_index(episodes, config), encoding="utf-8")
    (output_dir / "README.md").write_text(
        "# Comic Series Output\n\nGenerated from `skills/comic-series-pipeline/scripts/generate_comic_series.py`.\n",
        encoding="utf-8",
    )

    for article, episode in zip(articles, episodes):
        (episode_dir / f"ep-{episode.index:02d}.md").write_text(render_episode_md(article, episode), encoding="utf-8")
        (prompt_dir / f"ep-{episode.index:02d}.txt").write_text(episode.prompt + "\n", encoding="utf-8")
        (qa_dir / f"ep-{episode.index:02d}.json").write_text(
            json.dumps({"status": "not_run", "episode": episode.index}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


def interactive_config() -> tuple[dict, Path, Path]:
    print("Comic Series Pipeline")
    print("Answer one question at a time.\n")
    config = {
        "series_name": ask("Series name", "Continuous Comic Series"),
        "source_type": ask("What is the source material?", "markdown articles"),
        "source_dir": Path(ask("Where is the source directory?", str(ROOT / "articles"))),
        "output_dir": Path(ask("Where should outputs go?", str(DEFAULT_OUTPUT_DIR))),
        "main_character": {
            "name": ask("Main character name", "Protagonist"),
            "role": ask("Main character role", "Primary viewpoint character"),
            "appearance": ask("Main character appearance", "Filled in from the series brief"),
            "personality": ask("Main character personality", "Filled in from the series brief"),
            "default_emotion": ask("Main character default emotion", "Filled in from the series brief"),
        },
        "assistant_character": {
            "name": ask("Assistant name", "Assistant"),
            "role": ask("Assistant role", "Explains, clarifies, and checks boundaries"),
            "appearance": ask("Assistant appearance", "Filled in from the series brief"),
            "personality": ask("Assistant personality", "Clear, restrained, and direct"),
        },
        "style": {
            "format": ask("Visual format", "Filled in from the series brief"),
            "palette": ask("Color palette", "Filled in from the series brief"),
            "camera": ask("Camera style", "Filled in from the series brief"),
            "layout": ask("Episode layout", "Filled in from the series brief"),
        },
        "voice": {
            "tone": ask("Voice tone", "First person, plain language, short sentences"),
            "rules": [
                ask("Voice rule 1", "Explain a term the first time it appears"),
                ask("Voice rule 2", "Avoid expert tone and marketing tone"),
                ask("Voice rule 3", "One idea per paragraph"),
                ask("Voice rule 4", "Leave room for uncertainty, correction, and review"),
            ],
        },
        "ban_list": [
            ask("Ban rule 1", "Changing art style unexpectedly"),
            ask("Ban rule 2", "Changing the protagonist unexpectedly"),
            ask("Ban rule 3", "Overly hype-driven language"),
            ask("Ban rule 4", "Excessive technical jargon"),
            ask("Ban rule 5", "Trying to teach too many concepts at once"),
        ],
        "episode_rhythm": ask("Episode rhythm", "problem -> stuck -> misunderstanding -> explanation -> example -> practice"),
        "concept_fallback": ask("Concept fallback template", "{title}"),
        "analogy_fallback": ask("Analogy fallback template", "A plain-language way to understand {concept}"),
        "boundary_fallback": ask("Boundary fallback template", "{concept} has limits"),
        "summary_template": ask("Summary template", "{concept} in one sentence: what it is, what it can do, and what it cannot do."),
        "prompt_template": ask(
            "Prompt template",
            "Create a continuous comic episode titled '{title}'. Use the locked series bible. Core concept: {concept}. Analogy: {analogy}. Boundary: {boundary}. End with practice and summary.",
        ),
        "panel_1_scene": ask("Panel 1 scene", "The protagonist is confused by a new idea."),
        "panel_2_scene": ask("Panel 2 scene", "The protagonist tries to explain it simply."),
        "panel_3_scene": ask("Panel 3 scene", "The assistant highlights a common misunderstanding."),
        "panel_4_scene": ask("Panel 4 scene", "The protagonist connects it to a real use case."),
        "panel_5_scene": ask("Panel 5 scene", "The protagonist writes down the takeaway."),
        "panel_6_scene": ask("Panel 6 scene", "The protagonist closes the notebook and starts the exercise."),
        "panel_4_text": ask("Panel 4 text template", "This feels like a practical use of {concept}."),
        "panel_6_text": ask("Panel 6 text template", "Today’s practice is to apply {concept}."),
    }
    return config, config["source_dir"], config["output_dir"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Build a comic series pipeline output from source articles.")
    parser.add_argument("--source-dir", type=Path, help="Directory containing source markdown articles")
    parser.add_argument("--output-dir", type=Path, help="Directory for generated outputs")
    parser.add_argument("--config", type=Path, help="JSON file with interactive answers to skip prompts")
    args = parser.parse_args()

    if args.config:
        config = json.loads(args.config.read_text(encoding="utf-8"))
        source_dir = Path(args.source_dir or config["source_dir"])
        output_dir = Path(args.output_dir or config["output_dir"])
    elif args.source_dir and args.output_dir:
        config = {
            "series_name": "Continuous Comic Series",
            "source_type": "markdown articles",
            "source_dir": str(args.source_dir),
            "output_dir": str(args.output_dir),
            "main_character": {"name": "Protagonist"},
            "assistant_character": {"name": "Assistant"},
            "style": {},
            "voice": {},
            "ban_list": [],
            "episode_rhythm": "problem -> stuck -> misunderstanding -> explanation -> example -> practice",
            "concept_fallback": "{title}",
            "analogy_fallback": "A plain-language way to understand {concept}",
            "boundary_fallback": "{concept} has limits",
            "summary_template": "{concept} in one sentence: what it is, what it can do, and what it cannot do.",
            "prompt_template": "Create a continuous comic episode titled '{title}'. Core concept: {concept}. Analogy: {analogy}. Boundary: {boundary}.",
            "panel_1_scene": "The protagonist is confused by a new idea.",
            "panel_2_scene": "The protagonist tries to explain it simply.",
            "panel_3_scene": "The assistant highlights a common misunderstanding.",
            "panel_4_scene": "The protagonist connects it to a real use case.",
            "panel_5_scene": "The protagonist writes down the takeaway.",
            "panel_6_scene": "The protagonist closes the notebook and starts the exercise.",
            "panel_4_text": "This feels like a practical use of {concept}.",
            "panel_6_text": "Today’s practice is to apply {concept}.",
        }
        source_dir = args.source_dir
        output_dir = args.output_dir
    else:
        config, source_dir, output_dir = interactive_config()

    articles = read_articles(source_dir)
    bible = build_story_bible(config)
    episodes = [build_episode(article, config) for article in articles]
    write_outputs(output_dir, articles, episodes, bible, config)
    print(f"Generated {len(episodes)} episodes in {output_dir}")


if __name__ == "__main__":
    main()
