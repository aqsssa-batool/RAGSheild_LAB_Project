#!/bin/sh
# Creates a clean, meaningful commit history. Run once in the project root:  sh scripts/make_commits.sh
set -e
[ -d .git ] || git init -b main
c() { msg="$1"; shift; git add "$@" 2>/dev/null || true; git diff --cached --quiet || git commit -q -m "$msg"; }
c "chore: project skeleton, requirements, gitignore, env template" .gitignore .dockerignore requirements.txt requirements-extra.txt .env.example pytest.ini
c "feat(data_prep): document loader, PDF tables and vision-described figures" data_prep
c "feat(pipeline): chunking, dense + BM25 + RRF + reranker, embedding backends" pipeline/__init__.py pipeline/text.py pipeline/retrieval.py pipeline/embeddings.py
c "feat(shield): prompt-injection scanner with leetspeak and roman-urdu rules" pipeline/shield.py pipeline/security.py
c "feat(pipeline): LangChain LLM chain, claim-level judge, LangGraph workflow, autotuner" pipeline/llm.py pipeline/judge.py pipeline/workflow.py pipeline/tuner.py
c "feat(agent): calculator, python sandbox, web search tools and router" pipeline/tools.py pipeline/agent.py
c "feat(voice): Groq Whisper / faster-whisper STT and Edge TTS" pipeline/voice.py
c "feat(observability): telemetry, p95 latency, LangSmith + OpenTelemetry hooks" pipeline/telemetry.py
c "feat(api): FastAPI endpoints with SSE streaming and OpenAPI docs" api
c "feat(ui): 7-tab Streamlit dashboard with charts, voice and agent tools" ui
c "test: unit and API tests" tests data
c "build: multi-stage Dockerfile, compose, start script" deployment/Dockerfile deployment/docker-compose.yml deployment/start.sh
c "ci: GitHub Actions test + auto-deploy to Hugging Face Spaces" .github
c "docs: README, proposal, Spaces guide" README.md docs deployment/HF_SPACES.md scripts
c "chore: remaining files" .
git log --oneline
