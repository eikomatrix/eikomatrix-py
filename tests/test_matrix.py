"""Matrix construction, accessors and renderings."""

from __future__ import annotations

import pytest

import eikomatrix

# The 3x2 grid from eikomatrix's own matrix.rs unit test.
FLAT = [True, False, False, False, False, True]
ROWS = [[True, False, False], [False, False, True]]

# A 4x3 grid whose pattern differs at every row boundary.
GRID = [
    [True, False, True, False],
    [False, True, False, True],
    [True, True, False, False],
]
GRID_FLAT = [
    True,
    False,
    True,
    False,
    False,
    True,
    False,
    True,
    True,
    True,
    False,
    False,
]


def test_module_surface():
    assert eikomatrix.__version__ == "0.1.0"
    assert set(eikomatrix.__all__) == {
        "EikomatrixError",
        "LossEntry",
        "LossReport",
        "Matrix",
        "__version__",
    }
    assert issubclass(eikomatrix.EikomatrixError, ValueError)


def test_construct_from_flat_row_major_buffer():
    matrix = eikomatrix.Matrix(3, 2, FLAT, 2)
    assert matrix.width == 3
    assert matrix.height == 2
    assert matrix.quiet_zone == 2
    assert matrix.modules == FLAT
    assert matrix.rows() == ROWS


def test_construct_from_rows_matches_flat():
    from_rows = eikomatrix.Matrix(3, 2, ROWS, quiet_zone=2)
    from_flat = eikomatrix.Matrix(width=3, height=2, modules=FLAT, quiet_zone=2)
    assert from_rows == from_flat
    assert hash(from_rows) == hash(from_flat)
    assert from_rows.rows() == ROWS


def test_constructor_accepts_arbitrary_iterables():
    flat_generator = eikomatrix.Matrix(3, 2, (bool(cell) for cell in FLAT))
    rows_generator = eikomatrix.Matrix(
        3, 2, ((bool(cell) for cell in row) for row in ROWS)
    )
    tuples = eikomatrix.Matrix(3, 2, tuple(tuple(row) for row in ROWS))
    assert flat_generator == rows_generator == tuples
    assert flat_generator.quiet_zone == 0


def test_quiet_zone_defaults_to_zero_and_is_metadata_only():
    matrix = eikomatrix.Matrix(1, 1, [True])
    assert matrix.quiet_zone == 0
    assert (matrix.width, matrix.height) == (1, 1)
    assert matrix.modules == [True]
    assert eikomatrix.Matrix(1, 1, [True], quiet_zone=255).quiet_zone == 255


def test_module_and_is_dark_follow_crate_semantics():
    matrix = eikomatrix.Matrix(3, 2, FLAT, 2)
    assert matrix.module(0, 0) is True
    assert matrix.module(0, 2) is False
    assert matrix.module(1, 2) is True
    assert matrix.module(2, 0) is None
    assert matrix.module(0, 3) is None
    assert matrix.module(-1, 0) is None
    assert matrix.module(0, -1) is None
    assert matrix.is_dark(1, 2) is True
    assert matrix.is_dark(0, 1) is False
    assert matrix.is_dark(2, 0) is False
    assert matrix.is_dark(0, 3) is False
    assert matrix.is_dark(-1, 0) is False


def test_row_major_order_across_row_boundaries():
    matrix = eikomatrix.Matrix(4, 3, GRID)
    assert matrix.modules == GRID_FLAT
    assert matrix.rows() == GRID
    for row_index, row in enumerate(GRID):
        for column_index, dark in enumerate(row):
            assert matrix.module(row_index, column_index) is dark
            assert matrix.is_dark(row_index, column_index) is dark
    assert matrix.to_ascii() == "#.#.\n.#.#\n##..\n"


def test_modules_and_rows_return_fresh_copies():
    matrix = eikomatrix.Matrix(3, 2, FLAT)
    modules = matrix.modules
    modules[0] = False
    rows = matrix.rows()
    rows[0][0] = False
    assert matrix.modules == FLAT
    assert matrix.rows() == ROWS
    assert matrix.modules is not matrix.modules
    assert matrix.rows() is not matrix.rows()


def test_ascii_rendering_and_str():
    matrix = eikomatrix.Matrix(3, 2, FLAT, 2)
    assert matrix.to_ascii() == "#..\n..#\n"
    assert str(matrix) == "#..\n..#\n"
    assert repr(matrix) == "Matrix(width=3, height=2, quiet_zone=2)"


def test_equality_and_hashing():
    matrix = eikomatrix.Matrix(3, 2, FLAT, 2)
    same = eikomatrix.Matrix(3, 2, ROWS, 2)
    other_quiet_zone = eikomatrix.Matrix(3, 2, FLAT, 4)
    other_grid = eikomatrix.Matrix(3, 2, [True] * 6, 2)
    assert matrix == same
    assert matrix != other_quiet_zone
    assert matrix != other_grid
    assert matrix != FLAT
    assert hash(matrix) == hash(same)
    assert len({matrix, same, other_quiet_zone}) == 2
    assert {matrix: "ok"}[same] == "ok"


def test_matrix_is_immutable():
    matrix = eikomatrix.Matrix(3, 2, FLAT)
    with pytest.raises(AttributeError):
        matrix.width = 4  # type: ignore[misc]
    with pytest.raises(AttributeError):
        matrix.quiet_zone = 4  # type: ignore[misc]
