"""LossReport / LossEntry and the EikomatrixError report payload."""

from __future__ import annotations

import pytest

import eikomatrix


def loss_report_from_bad_matrix() -> eikomatrix.LossReport:
    with pytest.raises(eikomatrix.EikomatrixError) as info:
        eikomatrix.Matrix(2, 2, [True, True, True])
    return info.value.report


def test_faithful_report():
    report = eikomatrix.LossReport()
    faithful = eikomatrix.LossReport.faithful()
    assert report.is_faithful() is True
    assert faithful.is_faithful() is True
    assert report.entries == []
    assert faithful == report
    assert hash(faithful) == hash(report)
    assert str(report) == "faithful projection"
    assert repr(report) == "LossReport(faithful)"


def test_error_carries_the_loss_report():
    with pytest.raises(eikomatrix.EikomatrixError) as info:
        eikomatrix.Matrix(2, 2, [True, True, True])
    exc = info.value
    report = exc.report
    assert isinstance(report, eikomatrix.LossReport)
    assert report.is_faithful() is False
    assert len(report.entries) == 1
    entry = report.entries[0]
    assert isinstance(entry, eikomatrix.LossEntry)
    assert entry.code == "module-count"
    assert entry.detail == "matrix 2x2 expects 4 modules, got 3"
    assert str(entry) == "module-count: matrix 2x2 expects 4 modules, got 3"
    assert (
        repr(entry)
        == 'LossEntry(code="module-count", detail="matrix 2x2 expects 4 modules, got 3")'
    )
    assert exc.code == entry.code
    assert exc.detail == entry.detail
    assert str(exc) == "module-count: matrix 2x2 expects 4 modules, got 3"
    assert str(exc) == str(report)
    assert report.entries == [entry]
    assert repr(report) == f"LossReport(entries=[{entry!r}])"


def test_report_and_entries_compare_by_value():
    first = loss_report_from_bad_matrix()
    second = loss_report_from_bad_matrix()
    assert first == second
    assert hash(first) == hash(second)
    assert first.entries == second.entries
    assert first.entries[0] == second.entries[0]
    assert first.entries[0] != "module-count"
    assert first != eikomatrix.LossReport.faithful()
    assert eikomatrix.LossReport.faithful() != first
