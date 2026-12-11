# Deploy to Hugging Face Spaces (Docker SDK)

1. Create a new Space -> SDK: **Docker** -> Public.
2. Spaces needs a `Dockerfile` in the repo root: `cp deployment/Dockerfile Dockerfile`
3. Add this header at the very top of README.md:
   ```
   ---
   title: RAGShield Lab
   sdk: docker
   app_port: 8053
   ---
   ```
4. Push: `git remote add space https://huggingface.co/spaces/<user>/ragshield-lab && git push space main`
5. Space -> Settings -> Secrets: add `GROQ_API_KEY` (optional) for live Llama 3.3 70B, Whisper and vision (set `LLM_PROVIDER=groq`).
6. Put the Space URL in README.md ("Live demo").

**Note:** Spaces publishes only the UI port (8053). The container still runs the FastAPI backend internally on 8006
(the UI streams the benchmark from it). To show `/docs` publicly, either deploy the same image to Google Cloud Run with
`--port 8006` and command `uvicorn api.main:app --host 0.0.0.0 --port 8006`, or include OpenAPI screenshots in `docs/`.

Quick local check of the image:
```
docker build -f deployment/Dockerfile -t ragshield-lab .
docker run -p 8053:8053 -p 8006:8006 --env-file .env ragshield-lab
```
