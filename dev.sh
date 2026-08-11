#!/bin/bash
# OneKey Dev launcher: starts API + Worker + Frontend
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
source .venv/bin/activate

echo "🚀 Starting OneKey Dianshang..."

# Start API
echo "  ▸ API server on :8000"
(cd backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000) &
API_PID=$!

# Start Worker
echo "  ▸ Worker"
(cd backend && python -m app.worker.runner) &
WORKER_PID=$!

# Start Frontend
echo "  ▸ Frontend on :3000"
(cd frontend && node_modules/.bin/vite --port 3000 --host) &
FE_PID=$!

# Shutdown handler
trap "kill $API_PID $WORKER_PID $FE_PID 2>/dev/null; echo 'Stopped.'; exit" INT TERM

echo ""
echo "  Web UI:  http://localhost:3000"
echo "  API:     http://localhost:8000/api"
echo "  Docs:    http://localhost:8000/docs"
echo ""

wait
