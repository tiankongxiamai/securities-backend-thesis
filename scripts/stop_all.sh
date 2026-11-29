#!/usr/bin/env bash
# Stop the three FastAPI backends (Anvil keeps running; stop it with: pkill -f anvil)
pkill -f "uvicorn backend.centralized_api.app:app" || true
pkill -f "uvicorn backend.blockchain_api.app:app" || true
pkill -f "uvicorn backend.postgresql_api.app:app" || true
echo "backends stopped"
