"""The command line: one adapter per command group over the core modules.

``app`` holds ``main``, the entry point, re-exported here; ``support`` holds
what every group shares, and each other module one group of subcommands
(docs/development/architecture.md § The command line).
"""

from .app import main

__all__ = ["main"]
