"""The options a planner's session starts with: those of `scripts/runtime/planner_session.py`.

Loaded from the repository by path, as `library/conversation.py` loads the
dialogue's reading.
"""

from __future__ import annotations

import json
import shutil
import sys
import warnings
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from claude_agent_sdk import CanUseTool, CanUseToolShadowedWarning, ClaudeAgentOptions

from gpx_to_trip.cli.run import PLANNER_EFFORT_ENV, PLANNER_MODEL_ENV, PLANNER_SESSION_ENV
from gpx_to_trip_web.library.conversation import SCRIPTS

if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import planner_session

REPO = planner_session.REPO
SCRATCH = planner_session.SCRATCH
project_folder = planner_session.project_folder

# The pre-approved tools never reach the page's prompt, which is what is wanted.
warnings.filterwarnings("ignore", category=CanUseToolShadowedWarning)


@dataclass(frozen=True)
class Setup:
    """The session's settings that can differ from the launcher's: a smoke run narrows them."""

    denied: Sequence[Path | str] = ()
    domains: Sequence[str] = tuple(planner_session.DOMAINS)
    env: Mapping[str, str] = field(default_factory=dict)
    model: str = planner_session.MODEL
    effort: str = planner_session.EFFORT


def options(
    session: str,
    resumed: bool,
    cwd: Path,
    projects: Path,
    scratch: Path,
    ask: CanUseTool,
    note: Callable[[str], None],
    setup: Setup,
) -> ClaudeAgentOptions:
    """The launcher's session. ``ask`` answers a permission prompt, ``note`` takes stderr."""
    settings = planner_session.launch_settings(
        cwd,
        projects,
        scratch,
        resumed=session if resumed else None,
        also_denied=[Path(path) for path in setup.denied],
        domains=setup.domains,
    )
    return ClaudeAgentOptions(
        cwd=str(cwd),
        cli_path=shutil.which("claude"),
        system_prompt={"type": "preset", "preset": "claude_code"},
        setting_sources=["project"],
        strict_mcp_config=True,
        tools=planner_session.TOOLS,
        allowed_tools=planner_session.allowed(planner_session.TOOLS),
        skills=planner_session.SKILLS,
        permission_mode="acceptEdits",
        settings=json.dumps(settings),
        model=setup.model,
        effort=setup.effort,
        env={
            **setup.env,
            PLANNER_MODEL_ENV: setup.model,
            PLANNER_EFFORT_ENV: setup.effort,
            PLANNER_SESSION_ENV: session,
            # The server's own would make uv warn in each of the planner's calls.
            "VIRTUAL_ENV": "",
        },
        include_partial_messages=True,
        can_use_tool=ask,
        stderr=note,
        **({"resume": session} if resumed else {"session_id": session}),
    )
