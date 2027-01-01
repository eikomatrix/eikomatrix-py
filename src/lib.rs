//! Python bindings for the `eikomatrix` Matrix Symbol super-model.
//!
//! The extension module is a thin PyO3 shell over `eikomatrix`: the model
//! (the module grid, the quiet zone, the projection `LossReport`) comes from
//! the Rust crate; this crate only converts between Python objects and the
//! core's data model.
//!
//! ```python
//! import eikomatrix
//!
//! matrix = eikomatrix.Matrix(3, 2, [True, False, False, False, False, True], 2)
//! matrix.width, matrix.height, matrix.quiet_zone   # 3, 2, 2
//! matrix.module(0, 0)                              # True
//! matrix.is_dark(1, 2)                             # True
//! matrix.rows()                                    # [[True, False, False], [False, False, True]]
//! print(matrix)                                    # "#..\n..#\n"
//! ```

use std::hash::{Hash, Hasher};

use pyo3::create_exception;
use pyo3::exceptions::{PyTypeError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::{PyBytes, PyList, PyString};

use ::eikomatrix::{
    LossEntry as CoreLossEntry, LossReport as CoreLossReport, Matrix as CoreMatrix,
};

create_exception!(
    eikomatrix,
    EikomatrixError,
    PyValueError,
    "An error from the Eikomatrix Matrix Symbol Model. Subclasses ValueError.\n\n\
     Carries the LossReport that caused the failure as `report`, with the \
     first loss entry's `code` and `detail` as attributes."
);

/// Builds an `EikomatrixError` carrying `report` (message, `code`, `detail`
/// and the `report` attribute).
fn eikomatrix_error(py: Python<'_>, report: CoreLossReport) -> PyErr {
    let message = report.to_string();
    let code = report.entries().first().map(|entry| entry.code.clone());
    let detail = report.entries().first().map(|entry| entry.detail.clone());
    let err = EikomatrixError::new_err(message);
    let value = err.value(py);
    let _ = value.setattr("code", code);
    let _ = value.setattr("detail", detail);
    if let Ok(report) = Py::new(py, LossReport { inner: report }) {
        let _ = value.setattr("report", report);
    }
    err
}

fn type_name(obj: &Bound<'_, PyAny>) -> String {
    obj.get_type()
        .name()
        .map(|name| name.to_string_lossy().into_owned())
        .unwrap_or_else(|_| "object".to_string())
}

/// Collects the items of an iterable, reporting a `TypeError` when `obj` is
/// not iterable.
fn items_of<'py>(obj: &Bound<'py, PyAny>, what: &str) -> PyResult<Vec<Bound<'py, PyAny>>> {
    let iter = obj.try_iter().map_err(|_| {
        PyTypeError::new_err(format!(
            "{what}: expected an iterable, got {}",
            type_name(obj)
        ))
    })?;
    iter.collect::<PyResult<Vec<_>>>()
}

/// Extracts a Python `bool` (bool objects only, not ints), reporting a
/// `TypeError` naming the offending position otherwise.
fn bool_item(item: &Bound<'_, PyAny>, path: &str) -> PyResult<bool> {
    item.extract::<bool>().map_err(|_| {
        PyTypeError::new_err(format!("{path}: expected a bool, got {}", type_name(item)))
    })
}

/// Parses `modules` — either a flat iterable of bools in row-major order
/// (length `width * height`) or an iterable of `height` row iterables of
/// `width` bools each — into the flat row-major buffer `Matrix::new` takes.
fn parse_modules<'py>(
    py: Python<'py>,
    width: usize,
    height: usize,
    modules: &Bound<'py, PyAny>,
) -> PyResult<Vec<bool>> {
    if modules.is_instance_of::<PyString>() || modules.is_instance_of::<PyBytes>() {
        return Err(PyTypeError::new_err(format!(
            "modules: expected an iterable of bool or an iterable of rows of bool, got {}",
            type_name(modules)
        )));
    }
    let items = items_of(
        modules,
        "modules (expected an iterable of bool or an iterable of rows of bool)",
    )?;
    let is_flat = match items.first() {
        None => true,
        Some(first) => first.extract::<bool>().is_ok(),
    };
    if is_flat {
        let mut buffer = Vec::with_capacity(items.len());
        for (index, item) in items.iter().enumerate() {
            buffer.push(bool_item(item, &format!("modules[{index}]"))?);
        }
        return Ok(buffer);
    }
    // Not a flat bool buffer: the items must be rows. A first item that is
    // neither a bool nor iterable is a type error, not a count mismatch.
    if let Some(first) = items.first() {
        if first.extract::<bool>().is_err() && first.try_iter().is_err() {
            return Err(PyTypeError::new_err(format!(
                "modules[0]: expected a bool or a row (iterable of bool), got {}",
                type_name(first)
            )));
        }
    }
    if items.len() != height {
        return Err(eikomatrix_error(
            py,
            CoreLossReport::loss(
                "module-count",
                format!(
                    "matrix {width}x{height} expects {height} rows, got {}",
                    items.len()
                ),
            ),
        ));
    }
    let mut buffer = Vec::with_capacity(width.saturating_mul(height));
    for (row_index, row) in items.iter().enumerate() {
        let row_items = items_of(row, &format!("modules[{row_index}] row"))?;
        if row_items.len() != width {
            return Err(eikomatrix_error(
                py,
                CoreLossReport::loss(
                    "module-count",
                    format!(
                        "matrix {width}x{height} row {row_index} expects {width} modules, got {}",
                        row_items.len()
                    ),
                ),
            ));
        }
        for (column_index, cell) in row_items.iter().enumerate() {
            buffer.push(bool_item(
                cell,
                &format!("modules[{row_index}][{column_index}]"),
            )?);
        }
    }
    Ok(buffer)
}

/// One recorded loss: a stable machine-readable code and a human-readable
/// detail.
///
/// Obtained from `LossReport.entries`; instances are immutable.
#[pyclass(name = "LossEntry", module = "eikomatrix", frozen, eq, hash)]
#[derive(PartialEq, Eq)]
pub struct LossEntry {
    inner: CoreLossEntry,
}

impl Hash for LossEntry {
    fn hash<H: Hasher>(&self, state: &mut H) {
        self.inner.code.hash(state);
        self.inner.detail.hash(state);
    }
}

#[pymethods]
impl LossEntry {
    /// The stable machine-readable loss code (e.g. "module-count").
    #[getter]
    fn code(&self) -> &str {
        &self.inner.code
    }

    /// The human-readable loss detail.
    #[getter]
    fn detail(&self) -> &str {
        &self.inner.detail
    }

    fn __str__(&self) -> String {
        format!("{}: {}", self.inner.code, self.inner.detail)
    }

    fn __repr__(&self) -> String {
        format!(
            "LossEntry(code={:?}, detail={:?})",
            self.inner.code, self.inner.detail
        )
    }
}

/// The report a projection carries: empty when faithful, one entry per loss
/// when loud. It doubles as the projection error: `Matrix(...)` failures
/// carry one as `EikomatrixError.report`.
#[pyclass(name = "LossReport", module = "eikomatrix", frozen, eq, hash)]
#[derive(PartialEq, Eq)]
pub struct LossReport {
    inner: CoreLossReport,
}

impl Hash for LossReport {
    fn hash<H: Hasher>(&self, state: &mut H) {
        self.inner.entries().len().hash(state);
        for entry in self.inner.entries() {
            entry.code.hash(state);
            entry.detail.hash(state);
        }
    }
}

#[pymethods]
impl LossReport {
    /// The faithful report: nothing was lost (same as `LossReport.faithful()`).
    #[new]
    fn new() -> Self {
        Self {
            inner: CoreLossReport::faithful(),
        }
    }

    /// The faithful report: nothing was lost.
    #[staticmethod]
    fn faithful() -> Self {
        Self {
            inner: CoreLossReport::faithful(),
        }
    }

    /// Whether the projection lost nothing.
    fn is_faithful(&self) -> bool {
        self.inner.is_faithful()
    }

    /// The recorded losses in order.
    #[getter]
    fn entries(&self) -> Vec<LossEntry> {
        self.inner
            .entries()
            .iter()
            .cloned()
            .map(|inner| LossEntry { inner })
            .collect()
    }

    fn __str__(&self) -> String {
        self.inner.to_string()
    }

    fn __repr__(&self) -> String {
        if self.inner.is_faithful() {
            return "LossReport(faithful)".to_string();
        }
        let entries: Vec<String> = self
            .inner
            .entries()
            .iter()
            .map(|entry| {
                format!(
                    "LossEntry(code={:?}, detail={:?})",
                    entry.code, entry.detail
                )
            })
            .collect();
        format!("LossReport(entries=[{}])", entries.join(", "))
    }
}

/// A 2-D matrix symbol: the module grid plus its quiet zone (immutable).
///
/// `Matrix(width, height, modules, quiet_zone=0)`; `modules` is either a
/// flat iterable of bools in row-major order (`width * height` entries) or
/// an iterable of `height` rows of `width` bools each. `True` is a dark
/// module. The quiet zone is metadata — it is not part of the grid;
/// projections apply it.
#[pyclass(name = "Matrix", module = "eikomatrix", frozen, eq, hash)]
#[derive(PartialEq, Eq)]
pub struct Matrix {
    inner: CoreMatrix,
}

impl Hash for Matrix {
    fn hash<H: Hasher>(&self, state: &mut H) {
        self.inner.width.hash(state);
        self.inner.height.hash(state);
        self.inner.modules.hash(state);
        self.inner.quiet_zone.hash(state);
    }
}

#[pymethods]
impl Matrix {
    /// Builds a matrix symbol from its module grid.
    ///
    /// `modules` is either a flat iterable of bools in row-major order
    /// (`width * height` entries) or an iterable of `height` rows of
    /// `width` bools each; `True` is a dark module. `quiet_zone` is the
    /// light border in modules that projections apply around the grid
    /// (metadata, not part of the grid; 0-255, default 0).
    ///
    /// Raises `EikomatrixError` (a `ValueError`) when the extent is zero or
    /// negative, the module count does not match the extent, `width * height`
    /// overflows, or the quiet zone is outside 0-255; raises `TypeError`
    /// when `modules` is not bools or rows of bools.
    #[new]
    #[pyo3(signature = (width, height, modules, quiet_zone = 0))]
    fn new(
        py: Python<'_>,
        width: i64,
        height: i64,
        modules: &Bound<'_, PyAny>,
        quiet_zone: i64,
    ) -> PyResult<Self> {
        let (Ok(width), Ok(height)) = (usize::try_from(width), usize::try_from(height)) else {
            return Err(eikomatrix_error(
                py,
                CoreLossReport::loss(
                    "negative-dimension",
                    format!("matrix extent {width}x{height} must be non-negative"),
                ),
            ));
        };
        let Ok(quiet_zone) = u8::try_from(quiet_zone) else {
            return Err(eikomatrix_error(
                py,
                CoreLossReport::loss(
                    "quiet-zone",
                    format!("quiet zone {quiet_zone} must be in 0..=255"),
                ),
            ));
        };
        let flat = parse_modules(py, width, height, modules)?;
        let inner = CoreMatrix::new(width, height, flat, quiet_zone)
            .map_err(|report| eikomatrix_error(py, report))?;
        Ok(Self { inner })
    }

    /// The module grid width in modules.
    #[getter]
    fn width(&self) -> usize {
        self.inner.width
    }

    /// The module grid height in modules.
    #[getter]
    fn height(&self) -> usize {
        self.inner.height
    }

    /// The quiet zone width in modules (metadata, not part of the grid).
    #[getter]
    fn quiet_zone(&self) -> u8 {
        self.inner.quiet_zone
    }

    /// The module buffer as a flat list of booleans in row-major order
    /// (`True` = dark module); `len(modules) == width * height`.
    ///
    /// A fresh list is built on every access. Use `rows()` for the grid as
    /// a list of rows.
    #[getter]
    fn modules<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyList>> {
        PyList::new(py, self.inner.modules.iter().copied())
    }

    /// The module grid as a list of rows: `rows()[row][column]`, `True` =
    /// dark. There are `height` rows of `width` entries each. A fresh list
    /// is built on every call.
    fn rows<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyList>> {
        let rows = PyList::empty(py);
        for row in self.inner.rows() {
            rows.append(PyList::new(py, row.iter().copied())?)?;
        }
        Ok(rows)
    }

    /// Whether the module at `(row, column)` is dark; `None` when either
    /// index is out of bounds.
    fn module(&self, row: i64, column: i64) -> Option<bool> {
        let row = usize::try_from(row).ok()?;
        let column = usize::try_from(column).ok()?;
        self.inner.module(row, column)
    }

    /// Whether the module at `(row, column)` is dark; out-of-bounds reads
    /// are light (`False`).
    fn is_dark(&self, row: i64, column: i64) -> bool {
        let Ok(row) = usize::try_from(row) else {
            return false;
        };
        let Ok(column) = usize::try_from(column) else {
            return false;
        };
        self.inner.is_dark(row, column)
    }

    /// A compact ASCII rendering of the module grid: `#` dark, `.` light,
    /// one line per row (each line, including the last, ends with a newline).
    fn to_ascii(&self) -> String {
        self.inner.to_ascii()
    }

    /// The ASCII matrix rendering (same as `to_ascii()`).
    fn __str__(&self) -> String {
        self.inner.to_ascii()
    }

    fn __repr__(&self) -> String {
        format!(
            "Matrix(width={}, height={}, quiet_zone={})",
            self.inner.width, self.inner.height, self.inner.quiet_zone
        )
    }
}

/// Python bindings for the Eikomatrix Matrix Symbol Model.
#[pymodule]
fn eikomatrix(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add("__version__", env!("CARGO_PKG_VERSION"))?;
    module.add("EikomatrixError", module.py().get_type::<EikomatrixError>())?;
    module.add_class::<Matrix>()?;
    module.add_class::<LossReport>()?;
    module.add_class::<LossEntry>()?;
    // maturin's generated package wrapper re-exports through `import *`,
    // which follows `__all__` — keep `__version__` in it so
    // `eikomatrix.__version__` is visible. Set it last: PyO3 appends every
    // name added through `PyModule::add` to an existing list-valued `__all__`.
    module.add(
        "__all__",
        vec![
            "EikomatrixError",
            "LossEntry",
            "LossReport",
            "Matrix",
            "__version__",
        ],
    )?;
    Ok(())
}
