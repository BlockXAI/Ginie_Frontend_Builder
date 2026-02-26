#!/bin/bash

# Script to start the backend with proper environment variables
# This fixes the Pydantic v1 compatibility issue with Python 3.12

echo "🚀 Starting Game Builder Backend..."
echo ""

# Disable LangSmith tracing to avoid Pydantic v1 compatibility issues
export LANGCHAIN_TRACING_V2=false
export LANGSMITH_TRACING=false

# Load environment variables from .env if it exists
if [ -f .env ]; then
    echo "📄 Loading environment from .env"
    export $(cat .env | grep -v '^#' | xargs)
fi

# Start the server
echo "▶️  Starting Uvicorn on http://127.0.0.1:${PORT:-8000}"
echo ""
RELOAD_ARGS=""
if [ "${RELOAD:-0}" = "1" ]; then
    RELOAD_ARGS="--reload"
fi
if [ -x ".venv/bin/uvicorn" ]; then
    .venv/bin/uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000} ${RELOAD_ARGS}
else
    uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000} ${RELOAD_ARGS}
fi
