#!/bin/bash
set -e

echo "🚀 Starting Railway deployment..."

# Run database migrations if alembic exists
if [ -d "/app/alembic" ]; then
    echo "📊 Running database migrations..."
    alembic upgrade head
    echo "✅ Migrations complete!"
else
    echo "⚠️  No alembic directory found, skipping migrations"
fi

# Start the application
echo "🌐 Starting FastAPI server on port ${PORT:-8000}..."
exec python -m uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}
