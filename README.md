# comic-series-pipeline

This skill turns a source set into a continuous comic production pipeline.

## Interaction pattern
- Ask one question at a time.
- Collect only the missing inputs.
- Keep asking until the workflow is fully specified.
- Then produce the pipeline, spec, or implementation plan from those answers.

## Typical inputs
- source material
- desired output format
- consistency requirements
- automation level
- required artifacts

## Outputs
- story bible
- episode scripts
- prompts
- QA notes
- batch export folder

## Local script
The bundled script lives in:

`skills/comic-series-pipeline/scripts/generate_comic_series.py`

It is the current batch generator for the comic series workflow.
