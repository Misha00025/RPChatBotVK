#!/bin/sh
set -eu

python -m app.deployment.prepare_migration
python -m app.deployment.prepare_config
python -m app.deployment.prepare_state
exec python vk.py
