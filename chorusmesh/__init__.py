"""
ChorusMesh — cluster orchestration for PrismLib.

Requires a license key in CHORUSMESH_LICENSE_KEY.
30-day Developer trial is activated automatically with no key.

    from chorusmesh.license import load_license
    lic = load_license()
    print(lic.tier, lic.days_remaining, lic.message)
"""

from __future__ import annotations

import logging

from .license import LicenseError, LicenseInfo, load_license, require

__version__ = "0.1.0"
__all__ = ["load_license", "require", "LicenseInfo", "LicenseError"]

logger = logging.getLogger(__name__)

# Print license status on import (non-blocking)
_lic = load_license()
if _lic.trial or not _lic.valid:
    logger.warning("ChorusMesh: %s", _lic.message)
else:
    logger.info("ChorusMesh %s: %s", __version__, _lic.message)
