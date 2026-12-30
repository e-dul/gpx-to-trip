#!/usr/bin/env bash
# Start a planning session: interactive Claude Code, lean, from the repository root.
#
#     scripts/runtime/plan_trip.sh [--model MODEL] [--effort LEVEL]
#
# Then type /plan-trip and the trip, as in any session. The session loads the
# project's settings only (`.claude/`: the skill, the workers and their hooks),
# no MCP server, and the tools, sandbox and read rules of
# scripts/runtime/planner_session.py -- the session the smoke run measures
# (testing § 13). Its first call is about 18k below a VS Code chat's (testing
# § 11). The model and effort default to Sonnet at high, the smoke runs' setting
# (owner, 2026-12-29); both reach `new-run` through the environment with the
# session's id, and the run's manifest records them.
set -euo pipefail

model=sonnet
effort=high
while [ $# -gt 0 ]; do
    case "$1" in
        --model) model="$2"; shift 2 ;;
        --effort) effort="$2"; shift 2 ;;
        -h|--help) sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
        *) echo "plan_trip.sh: unknown argument: $1" >&2; exit 1 ;;
    esac
done

cd "$(dirname "$0")/../.."
tools="$(uv run python scripts/runtime/planner_session.py tools)"
allowed="$(uv run python scripts/runtime/planner_session.py allowed)"
settings="$(uv run python scripts/runtime/planner_session.py settings)"

export GPX_TO_TRIP_PLANNER_MODEL="$model"
export GPX_TO_TRIP_PLANNER_EFFORT="$effort"
GPX_TO_TRIP_PLANNER_SESSION="$(uv run python -c 'import uuid; print(uuid.uuid4())')"
export GPX_TO_TRIP_PLANNER_SESSION
exec claude \
    --session-id "$GPX_TO_TRIP_PLANNER_SESSION" \
    --setting-sources project \
    --strict-mcp-config \
    --tools "$tools" \
    --allowedTools "$allowed" \
    --permission-mode acceptEdits \
    --model "$model" \
    --effort "$effort" \
    --settings "$settings"
