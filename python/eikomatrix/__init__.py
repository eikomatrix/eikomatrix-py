"""eikomatrix — the Eikomatrix Matrix Symbol super-model.

The compiled extension module lives in ``eikomatrix.eikomatrix``; this
package re-exports its public API (``Matrix``, ``LossReport``,
``LossEntry`` and ``EikomatrixError``).
"""

from .eikomatrix import *  # noqa: F403
from . import eikomatrix

__doc__ = eikomatrix.__doc__
if hasattr(eikomatrix, "__all__"):
    __all__ = eikomatrix.__all__
