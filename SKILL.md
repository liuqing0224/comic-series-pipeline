---
name: comic-series-pipeline
description: Use when turning a source set into a continuous comic production pipeline and the needed inputs must be collected through a sequence of questions before building the workflow.
---

# Comic Series Pipeline

## Overview
This skill is for building a reusable production workflow, not a single comic prompt.
It is generic on purpose: it should collect missing information by asking one question at a time, then turn the answers into a stable comic pipeline.

## What This Pipeline Produces
- one series bible
- one normalized lesson card per article
- one storyboard per episode
- one render prompt per panel or episode
- one QA report per episode
- one batch output folder for reruns and review

## What To Ask First
Ask only the missing inputs, one question per turn.
Typical sequence:
1. What is the source material?
2. Is the output a short comic, a series, or a batch pipeline?
3. How consistent must characters and style be?
4. Should the process favor automation or manual control?
5. What final artifacts are required?

## Workflow
1. Scan the source articles in order.
2. Compress each article into a lesson card.
3. Build and lock the series bible from the first pass.
4. Generate one storyboard per episode.
5. Render prompts that inherit the locked bible.
6. Run consistency checks on character, style, voice, and knowledge coverage.
7. Retry or route to review when a check fails.
8. Assemble the approved outputs into a long series archive.

## Series Bible Rules
- Lock the cast early.
- Keep supporting characters minimal.
- Freeze hairstyle, clothes, palette, and facial style.
- Freeze voice: first person, short lines, plain language.
- Freeze episode rhythm: problem -> stuck -> misunderstanding -> explanation -> example -> practice.
- Never let later episodes rewrite the bible unless a new version is explicitly created.

## Episode Rules
- One episode should carry one core concept.
- The episode must include a life-like analogy.
- The episode must include a boundary or common mistake.
- The episode must end with a practice task.
- Keep the story readable by humans before it is drawable by image tools.

## Prompt Rules
- Always inject the series bible into the prompt.
- Always keep character descriptions exact and reused.
- Always keep art direction fixed across the batch.
- Do not invent new style words in later episodes.

## QA Rules
- Flag character drift.
- Flag style drift.
- Flag voice drift.
- Flag missing concept coverage.
- Flag episodes that feel crowded or try to teach too much.
- Failures should point to the article, episode, or panel that caused them.

## Output Location
Prefer a stable batch output folder such as `generated/comic-series/` with:
- `series_bible.json`
- `manifest.json`
- `index.md`
- `full_series.md`
- `episodes/day-xx.md`
- `prompts/day-xx.txt`
- `qa/`

## How To Use This Skill
- Start by asking the smallest missing question.
- Do not invent defaults for core constraints.
- Keep each answer in the pipeline context and use it to refine the next question.
- Once the scope is clear, convert the answers into a production workflow or skill spec.

## Common Mistakes
- Treating each article like a fresh one-off comic.
- Letting the cast change by episode.
- Letting the art style drift.
- Packing too many concepts into one episode.
- Skipping QA because the first draft “looks fine.”
