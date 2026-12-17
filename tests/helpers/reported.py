"""Warning categories for findings a test reports and never fails.

They live here rather than in the test module that raises them: under
``pytest -n`` a worker sends each warning to the controller by its category's
module, and a test module is not importable by name there, while ``helpers.*``
is.
"""

from __future__ import annotations


class BudgetWarning(UserWarning):
    """An item over its size budget."""


class BudgetDistribution(UserWarning):
    """How one kind of item is spread against its size limit; filtered out by default."""


class BaselineDifference(UserWarning):
    """A scenario's figures differ from its tracked baseline: reported, never failed."""
