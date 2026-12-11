# Creates a clean commit history (PowerShell). Run in the project root:  powershell -ExecutionPolicy Bypass -File scripts/make_commits.ps1
if (-not (Test-Path .git)) { git init -b main }
function C($msg, [string[]]$paths) { git add $paths 2>$null; git diff --cached --quiet; if ($LASTEXITCODE -ne 0) { git commit -q -m $msg } }
C "chore: project skeleton, requirements, gitignore, env template" @(".gitignore",".dockerignore","requirements.txt","requirements-extra.txt",".env.example","pytest.ini")
C "feat(data_prep): document loader, PDF tables and vision-described figures" @("data_prep")
C "feat(pipeline): chunking, dense + BM25 + RRF + reranker, embedding backends" @("pipeline/__init__.py","pipeline/text.py","pipeline/retrieval.py","pipeline/embeddings.py")
C "feat(shield): prompt-injection scanner with leetspeak and roman-urdu rules" @("pipeline/shield.py","pipeline/security.py")
C "feat(pipeline): LangChain LLM chain, claim-level judge, LangGraph workflow, autotuner" @("pipeline/llm.py","pipeline/judge.py","pipeline/workflow.py","pipeline/tuner.py")
C "feat(agent): calculator, python sandbox, web search tools and router" @("pipeline/tools.py","pipeline/agent.py")
C "feat(voice): Groq Whisper / faster-whisper STT and Edge TTS" @("pipeline/voice.py")
C "feat(observability): telemetry, p95 latency, LangSmith + OpenTelemetry hooks" @("pipeline/telemetry.py")
C "feat(api): FastAPI endpoints with SSE streaming and OpenAPI docs" @("api")
C "feat(ui): 7-tab Streamlit dashboard with charts, voice and agent tools" @("ui")
C "test: unit and API tests" @("tests","data")
C "build: multi-stage Dockerfile, compose, start script" @("deployment/Dockerfile","deployment/docker-compose.yml","deployment/start.sh")
C "ci: GitHub Actions test + auto-deploy to Hugging Face Spaces" @(".github")
C "docs: README, proposal, Spaces guide" @("README.md","docs","deployment/HF_SPACES.md","scripts")
C "chore: remaining files" @(".")
git log --oneline
