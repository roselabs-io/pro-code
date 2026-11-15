#!/bin/sh
set -e
alembic upgrade head
# Host "0" is the wildcard address: the server listens on every interface of the container.
exec uvicorn app.main:app --host 0 --port 8000
