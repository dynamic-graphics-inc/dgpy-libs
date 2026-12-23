# -*- coding: utf-8 -*-
"""h5._deprecated ~ PEP 702 `deprecated` (stdlib on 3.13+)"""

from __future__ import annotations

import sys

if sys.version_info >= (3, 13):  # pragma: no cover
    from warnings import deprecated
else:  # pragma: no cover
    from typing_extensions import deprecated

__all__ = ("deprecated",)
