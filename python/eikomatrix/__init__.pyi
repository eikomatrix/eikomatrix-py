"""Type stubs for the ``eikomatrix`` extension module.

The Eikomatrix Matrix Symbol Model: the format-free 2-D matrix-symbol
super-model (the module grid plus its quiet zone, and the projection
``LossReport``).

Exported names are also available as attributes of ``eikomatrix``.
"""

from typing import Iterable

__version__: str
__all__: list[str]

class LossEntry:
    """One recorded loss: a stable code and a human-readable detail."""

    @property
    def code(self) -> str:
        """The stable machine-readable loss code (e.g. ``"module-count"``)."""

    @property
    def detail(self) -> str:
        """The human-readable loss detail."""

    def __eq__(self, other: object) -> bool:
        """Loss entries compare equal by code and detail."""

    def __hash__(self) -> int:
        """Hash of the code and detail."""

    def __str__(self) -> str:
        """``"code: detail"``."""

    def __repr__(self) -> str:
        """Developer representation."""

class LossReport:
    """The report a projection carries: empty when faithful, one entry per
    loss when loud. It doubles as the projection error: failures during
    ``Matrix`` construction carry one as ``EikomatrixError.report``."""

    def __init__(self) -> None:
        """The faithful report (same as ``LossReport.faithful()``)."""

    @staticmethod
    def faithful() -> LossReport:
        """The faithful report: nothing was lost."""

    def is_faithful(self) -> bool:
        """Whether the projection lost nothing."""

    @property
    def entries(self) -> list[LossEntry]:
        """The recorded losses in order."""

    def __eq__(self, other: object) -> bool:
        """Reports compare equal when their recorded losses are equal."""

    def __hash__(self) -> int:
        """Hash of the recorded losses."""

    def __str__(self) -> str:
        """``"faithful projection"``, or the losses joined by ``"; "``."""

    def __repr__(self) -> str:
        """Developer representation."""

class EikomatrixError(ValueError):
    """An error from the Eikomatrix Matrix Symbol Model.

    Raised when a matrix cannot be constructed: a zero or negative extent,
    a module buffer whose length does not match the extent, a ``width *
    height`` overflow, or a quiet zone outside 0-255. Subclasses
    ``ValueError``.
    """

    report: LossReport
    """The ``LossReport`` describing the failure."""

    code: str | None
    """The ``code`` of the first loss entry in ``report.entries``."""

    detail: str | None
    """The ``detail`` of the first loss entry in ``report.entries``."""

class Matrix:
    """A 2-D matrix symbol: the module grid plus its quiet zone (immutable).

    Instances are immutable, compare equal when their ``width``, ``height``,
    ``modules`` and ``quiet_zone`` are equal, and are hashable.
    """

    def __init__(
        self,
        width: int,
        height: int,
        modules: Iterable[bool] | Iterable[Iterable[bool]],
        quiet_zone: int = 0,
    ) -> None:
        """Build a matrix symbol from its module grid.

        ``modules`` is either a flat iterable of bools in row-major order
        (``width * height`` entries) or an iterable of ``height`` rows of
        ``width`` bools each; ``True`` is a dark module. ``quiet_zone`` is
        the light border in modules that projections apply around the grid
        (metadata, not part of the grid; 0-255, default 0).

        Raises ``EikomatrixError`` (a ``ValueError``) when the extent is
        zero or negative, the module count does not match the extent,
        ``width * height`` overflows, or the quiet zone is outside 0-255;
        raises ``TypeError`` when ``modules`` is not bools or rows of bools.
        """

    @property
    def width(self) -> int:
        """The module grid width in modules."""

    @property
    def height(self) -> int:
        """The module grid height in modules."""

    @property
    def quiet_zone(self) -> int:
        """The quiet zone width in modules (metadata, not part of the grid)."""

    @property
    def modules(self) -> list[bool]:
        """The module buffer as a flat list of booleans in row-major order
        (``True`` = dark module); ``len(modules) == width * height``.

        A fresh list is built on every access. Use ``rows()`` for the grid
        as a list of rows."""

    def rows(self) -> list[list[bool]]:
        """The module grid as a list of rows:
        ``rows()[row][column]``, ``True`` = dark. There are ``height`` rows
        of ``width`` entries each. A fresh list is built on every call."""

    def module(self, row: int, column: int) -> bool | None:
        """Whether ``(row, column)`` is dark; ``None`` when either index is
        out of bounds."""

    def is_dark(self, row: int, column: int) -> bool:
        """Whether ``(row, column)`` is dark; out-of-bounds reads are light
        (``False``)."""

    def to_ascii(self) -> str:
        """Compact ASCII rendering: ``#`` dark, ``.`` light, one line per
        row (each line, including the last, ends with a newline)."""

    def __str__(self) -> str:
        """Same as ``to_ascii()``."""

    def __repr__(self) -> str:
        """Developer representation."""

    def __eq__(self, other: object) -> bool:
        """Matrices compare equal when their width, height, modules and
        quiet zone are equal."""

    def __hash__(self) -> int:
        """Hash of the width, height, modules and quiet zone."""
