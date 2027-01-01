"""Typed usage sample for the eikomatrix stubs; checked with mypy --strict in CI.

Not collected by pytest (the file name does not match the test pattern).
"""

import eikomatrix

matrix: eikomatrix.Matrix = eikomatrix.Matrix(
    3, 2, [True, False, False, False, False, True], quiet_zone=2
)
from_rows: eikomatrix.Matrix = eikomatrix.Matrix(
    3, 2, [[True, False, False], [False, False, True]]
)

width: int = matrix.width
height: int = matrix.height
quiet_zone: int = matrix.quiet_zone
modules: list[bool] = matrix.modules
rows: list[list[bool]] = matrix.rows()
row: bool | None = matrix.module(0, 0)
dark: bool = matrix.is_dark(0, 0)
ascii_text: str = matrix.to_ascii()
matrix_str: str = str(matrix)

report: eikomatrix.LossReport = eikomatrix.LossReport.faithful()
faithful_report: eikomatrix.LossReport = eikomatrix.LossReport()
entries: list[eikomatrix.LossEntry] = report.entries
is_faithful: bool = report.is_faithful()
entry_code: str = entries[0].code if entries else ""

try:
    eikomatrix.Matrix(2, 2, [True, True, True])
except eikomatrix.EikomatrixError as exc:
    message: str = str(exc)
    code: str | None = exc.code
    detail: str | None = exc.detail
    failure_report: eikomatrix.LossReport = exc.report
