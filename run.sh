#!/bin/bash
# OneKey Dianshang - Quick start script
# Starts backend API server and worker process

set -e
cd "$(dirname "$0")"
source .venv/bin/activate

PORT=${PORT:-8000}
WORKERS=${WORKERS:-2}

echo "Starting OneKey Dianshang..."

# Start API server in background
echo "  API server on :$PORT"
python -m uvicorn app.main:app --host 0.0.0.0 --port $PORT &
API_PID=$!

# Start worker in background
echo "  Worker (concurrency=$WORKERS)"
python -m app.worker.runner &
WORKER_PID=$!

# Handle shutdown
trap "kill $API_PID $WORKER_PID 2>/dev/null; exit" INT TERM

echo ""
echo "  Web UI:  http://localhost:3000 (run 'cd frontend && npm run dev')"
echo "  API:     http://localhost:$PORT/api"
echo "  Docs:    http://localhost:$PORT/docs"
echo ""

# Wait for processes
wait
