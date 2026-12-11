# Web Agent Fix

## Root causes
- The web-search branch passed search snippets to the document-RAG `llm.generate()` function. Its system prompt instructed the model to answer only from uploaded documents and to return `I could not find this in the documents.` when the supplied context did not answer the question.
- The web-search dependency was not installed in the audit runtime. `tools.web_search()` returned a diagnostic result (`Web search unavailable`) rather than actual search results, but the agent did not surface that condition clearly.

## Changes
- Added a dedicated `generate_from_web()` path with a web-results-only prompt for configured live models.
- In local deterministic mode, the app now displays actual returned web snippets and URLs rather than using the document-only fallback.
- Search dependency/network failures are reported as web-search failures, not as missing PDF content.
- Agent trace now records result count and shielded search results.
- Added regression tests for successful web results, empty results, and missing search dependency.

## Validation
- `python -m compileall -q pipeline ui api tests`: passed.
- `pytest -q`: 32 passed.
- Live external web search could not be verified in this environment because `duckduckgo-search` is not installed and package/network access is unavailable. Install project requirements and verify web access on the target computer.
