#!/bin/sh
# One container, two processes: FastAPI backend (8006) + Streamlit UI (8053).
uvicorn api.main:app --host 0.0.0.0 --port 8006 &
API_PID=$!
trap "kill $API_PID" EXIT
for i in 1 2 3 4 5 6 7 8 9 10; do
  python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8006/health',timeout=2)" 2>/dev/null && break
  sleep 1
done
exec streamlit run ui/app.py --server.port 8053 --server.address 0.0.0.0 \
  --server.enableCORS=false --server.enableXsrfProtection=false --browser.gatherUsageStats=false
