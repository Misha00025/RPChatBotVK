#!/bin/sh
set -eu

if [ "$#" -gt 1 ]; then
    printf '%s\n' "usage: sh start.sh [vk|tui]" >&2
    exit 2
fi

mode=${1:-vk}
case "$mode" in
    vk) program=vk.py ;;
    tui) program=tui.py ;;
    *)
        printf '%s\n' "usage: sh start.sh [vk|tui]" >&2
        exit 2
        ;;
esac

python -m app.deployment.prepare_migration
python -m app.deployment.prepare_config "$mode"
python -m app.deployment.prepare_state
exec python "$program"
