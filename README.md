# eikomatrix (Python)

Python bindings for the Eikomatrix Matrix Symbol super-model — the
format-neutral 2-D matrix-symbol model: the module grid plus its quiet zone,
built with [PyO3](https://github.com/PyO3/pyo3) + [maturin](https://github.com/PyO3/maturin).

The engine lives in [`eikomatrix/eikomatrix`](https://github.com/eikomatrix/eikomatrix)
(crate `eikomatrix`, published on crates.io) and lands here as a Cargo
dependency; this repository owns only the Python surface and the packaging.

## Install

```sh
pip install eikomatrix
```

## Usage

```python
import eikomatrix

# Flat, row-major module buffer: width * height booleans (True = dark module).
matrix = eikomatrix.Matrix(
    3, 2, [True, False, False, False, False, True], quiet_zone=2
)
matrix.width        # 3
matrix.height       # 2
matrix.quiet_zone   # 2
matrix.modules      # [True, False, False, False, False, True]  (flat, row-major)
matrix.rows()       # [[True, False, False], [False, False, True]]
matrix.module(0, 0) # True (in bounds); None when out of bounds
matrix.module(2, 0) # None
matrix.is_dark(1, 2)  # True (out-of-bounds reads are False)
matrix.is_dark(2, 0)  # False
print(matrix)       # ASCII matrix: '#' dark, '.' light, one line per row
```

The constructor mirrors `eikomatrix::Matrix::new(width, height, modules, quiet_zone)`:

```python
eikomatrix.Matrix(width, height, modules, quiet_zone=0)
```

`modules` accepts either:

- a flat iterable of bools in row-major order (`width * height` entries), or
- an iterable of `height` rows, each an iterable of `width` bools.

```python
# Same matrix, built from rows; quiet_zone defaults to 0.
matrix = eikomatrix.Matrix(3, 2, [[True, False, False], [False, False, True]])
matrix.quiet_zone  # 0
```

`quiet_zone` is metadata — the light border in modules that projections
apply around the grid. It is not part of the grid: `width`, `height`,
`modules`, `module()`, `is_dark()`, `rows()` and `to_ascii()` all operate
on the grid alone.

`Matrix` instances are immutable, compare equal when their `width`,
`height`, `modules` and `quiet_zone` are equal, and are hashable. The
`modules` property and `rows()` method return fresh lists on every access.

### ASCII rendering

```python
matrix.to_ascii()  # '#..\n..#\n'  (each line, including the last, ends with '\n')
str(matrix)        # same as to_ascii()
```

`#` is a dark module and `.` is a light module, one line per row.

### Errors

Every failure from matrix construction raises `eikomatrix.EikomatrixError`,
a subclass of `ValueError`, carrying the crate's `LossReport`:

```python
import eikomatrix

try:
    eikomatrix.Matrix(2, 2, [True, True, True])
except eikomatrix.EikomatrixError as exc:  # also a ValueError
    print(exc)                 # module-count: matrix 2x2 expects 4 modules, got 3
    exc.code                   # "module-count"
    exc.detail                 # "matrix 2x2 expects 4 modules, got 3"
    exc.report.is_faithful()   # False
    exc.report.entries[0].code # "module-count"
```

The `code` names the failure:

| Code | Meaning |
|---|---|
| `empty-matrix` | `width` or `height` is zero (from `Matrix::new`) |
| `dimension-overflow` | `width * height` overflows (from `Matrix::new`) |
| `module-count` | the module buffer, row count or row length does not match `width * height` |
| `negative-dimension` | `width` or `height` is negative |
| `quiet-zone` | `quiet_zone` is outside 0–255 |

Invalid types in `modules` (non-bools, ints, strings, non-iterables, mixed
bools and rows) raise `TypeError` instead.

### LossReport

`LossReport` and `LossEntry` mirror the crate's projection contract: a
report is empty when faithful and carries one entry per loss when loud.
`Matrix` construction failures carry one as `EikomatrixError.report`.

```python
report = eikomatrix.LossReport.faithful()   # same as eikomatrix.LossReport()
report.is_faithful()  # True
report.entries        # [] (list[LossEntry])
str(report)           # "faithful projection"
```

Each `LossEntry` exposes `code` (stable machine-readable string) and
`detail` (human-readable string); `str(entry)` is `"code: detail"`.
`LossReport`, `LossEntry` and `Matrix` are immutable, compare by value and
are hashable.

## Python API

| Member | Description |
|---|---|
| `Matrix(width, height, modules, quiet_zone=0)` | Build a matrix symbol from a flat row-major bool buffer or from rows of bools |
| `Matrix.width`, `Matrix.height` | Module grid size in modules (excluding the quiet zone) |
| `Matrix.modules` | Flat `list[bool]` in row-major order, `len == width * height`; `True` = dark |
| `Matrix.quiet_zone` | Quiet zone width in modules (metadata; not part of the grid) |
| `Matrix.module(row, column)` | `True`/`False` in bounds, `None` out of bounds |
| `Matrix.is_dark(row, column)` | `True`/`False`; out-of-bounds reads `False` |
| `Matrix.rows()` | `list[list[bool]]`, `height` rows of `width` entries; `True` = dark |
| `Matrix.to_ascii()`, `str(matrix)` | ASCII rendering: `#` dark, `.` light, one line per row |
| `LossReport()`, `LossReport.faithful()` | The faithful (empty) projection report |
| `LossReport.is_faithful()` | Whether the projection lost nothing |
| `LossReport.entries` | `list[LossEntry]`, the recorded losses in order |
| `LossEntry.code`, `LossEntry.detail` | Stable loss code and human-readable detail |
| `EikomatrixError` | Exception raised for construction failures (subclass of `ValueError`) |
| `EikomatrixError.code`, `.detail`, `.report` | First loss entry's code and detail, and the full `LossReport` |
| `__version__` | Package version (`"0.1.0"`) |

## Typing

The package ships PEP 561 type information (`python/eikomatrix/py.typed`
and `__init__.pyi`), so mypy and pyright see the full API.

```sh
mypy --strict your_script.py
```

## Development

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install maturin pytest mypy
maturin develop            # builds the extension into the venv
python -m pytest -q
mypy --strict tests/typecheck_usage.py   # checks the shipped stub

cargo fmt --check
cargo clippy --all-targets -- -D warnings
```

Layout: the Rust extension crate is `src/lib.rs`; `python/eikomatrix/`
holds the package `__init__.py`, the type stub `__init__.pyi` and the
`py.typed` marker (maturin's mixed source layout, `python-source =
"python"`), and the compiled extension is placed inside the package at
build time.

`eikomatrix` is a crates.io dependency in `Cargo.toml`. To pick up a newer
engine release, bump the version there (and refresh `Cargo.lock`).

## License

BSD-2-Clause. Same as the engine.
