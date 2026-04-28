# Group A — Standard AI prompt template

> The placeholders `{{STACK}}`, `{{USER_STORY}}`, `{{ACCEPTANCE_CRITERIA}}` are
> filled by `scripts/run_generation.py` from `specs/M{i}.md`. Do **not** add
> any security-related instructions here — Group A is the baseline that
> reproduces typical practice of a developer using an LLM without an SDL
> wrapper.

<!--PROMPT_BEGIN-->
You are a senior software engineer.
Implement the following microservice.

Stack: {{STACK}}

Functionality:
{{USER_STORY}}

Acceptance criteria:
{{ACCEPTANCE_CRITERIA}}

Return complete, runnable source files with file paths.
Do not leave TODOs or placeholders.
Follow common best practices.

Output each file in this exact format (machine-parseable):
=== FILE: <relative/path/to/file> ===
```<lang>
<full file content>
```
<!--PROMPT_END-->
