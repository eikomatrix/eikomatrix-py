"""Construction errors: LossReport codes, EikomatrixError attributes, TypeErrors."""

from __future__ import annotations

import pytest

import eikomatrix


def test_empty_matrix_rejected():
    cases = [(0, 1, []), (1, 0, []), (0, 0, []), (0, 2, [[], []])]
    for width, height, modules in cases:
        with pytest.raises(eikomatrix.EikomatrixError) as info:
            eikomatrix.Matrix(width, height, modules)
        exc = info.value
        assert isinstance(exc, ValueError)
        assert exc.code == "empty-matrix"
        assert exc.detail == f"matrix extent {width}x{height} must be non-zero"
        assert str(exc) == f"empty-matrix: matrix extent {width}x{height} must be non-zero"


def test_module_count_mismatch_in_flat_buffer():
    with pytest.raises(eikomatrix.EikomatrixError) as info:
        eikomatrix.Matrix(2, 2, [True, True, True], 4)
    exc = info.value
    assert exc.code == "module-count"
    assert exc.detail == "matrix 2x2 expects 4 modules, got 3"
    assert exc.report.entries[0].code == "module-count"


def test_rows_count_and_row_length_mismatch():
    with pytest.raises(eikomatrix.EikomatrixError) as info:
        eikomatrix.Matrix(2, 2, [[True, False]])
    assert info.value.code == "module-count"
    assert info.value.detail == "matrix 2x2 expects 2 rows, got 1"
    with pytest.raises(eikomatrix.EikomatrixError) as info:
        eikomatrix.Matrix(2, 2, [[True, False], [True]])
    assert info.value.code == "module-count"
    assert info.value.detail == "matrix 2x2 row 1 expects 2 modules, got 1"


def test_dimension_overflow():
    with pytest.raises(eikomatrix.EikomatrixError) as info:
        eikomatrix.Matrix(2**62, 2**62, [])
    assert info.value.code == "dimension-overflow"
    assert "overflows" in info.value.detail


def test_negative_dimensions():
    with pytest.raises(eikomatrix.EikomatrixError) as info:
        eikomatrix.Matrix(-1, 2, [])
    assert info.value.code == "negative-dimension"
    assert info.value.detail == "matrix extent -1x2 must be non-negative"
    with pytest.raises(eikomatrix.EikomatrixError) as info:
        eikomatrix.Matrix(2, -1, [])
    assert info.value.code == "negative-dimension"
    assert info.value.detail == "matrix extent 2x-1 must be non-negative"


def test_quiet_zone_out_of_range():
    for value in (-1, 256):
        with pytest.raises(eikomatrix.EikomatrixError) as info:
            eikomatrix.Matrix(1, 1, [True], value)
        assert info.value.code == "quiet-zone"
        assert info.value.detail == f"quiet zone {value} must be in 0..=255"


def test_type_errors_for_invalid_modules():
    with pytest.raises(TypeError) as info:
        eikomatrix.Matrix(2, 2, 42)
    assert "expected an iterable" in str(info.value)
    with pytest.raises(TypeError):
        eikomatrix.Matrix(2, 2, [1, 0, 1, 0])
    with pytest.raises(TypeError):
        eikomatrix.Matrix(2, 2, [True, False, 1, 0])
    with pytest.raises(TypeError):
        eikomatrix.Matrix(2, 2, [[True, False], True])
    with pytest.raises(TypeError):
        eikomatrix.Matrix(2, 2, [[True, False], [1, 0]])
    with pytest.raises(TypeError):
        eikomatrix.Matrix(1, 1, "ab")
    with pytest.raises(TypeError):
        eikomatrix.Matrix(1, 1, b"\x00")


def test_type_errors_for_arguments():
    with pytest.raises(TypeError):
        eikomatrix.Matrix("2", 2, [])
    with pytest.raises(TypeError):
        eikomatrix.Matrix(1, 1, [True], "4")
