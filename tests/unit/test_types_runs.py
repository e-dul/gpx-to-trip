"""The records of a run's calls: what a response says of a document."""

from __future__ import annotations

from pathlib import Path

from gpx_to_trip.types.runs import Document, DocumentRead


def _document(written: bool) -> Document:
    return Document(
        Path("/r/plan/plan-001.json"), "plan/plan-001.json", "plan", 1, "version", written=written
    )


def test_an_unchanged_document_is_never_said_to_be_written():
    assert _document(True).stated == "Written to plan/plan-001.json"
    assert _document(False).stated.startswith("Unchanged: plan/plan-001.json")


def test_a_read_that_found_nothing_leaves_every_figure_unknown():
    assert DocumentRead(None, None, "none").to_dict() == {
        "path": None,
        "chosen": "none",
        "kind": None,
        "number": None,
        "parameters": None,
    }
