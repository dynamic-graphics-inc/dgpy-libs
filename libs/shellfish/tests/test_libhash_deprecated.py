# -*- coding: utf-8 -*-
from __future__ import annotations

import importlib
import sys

import pytest


def test_libhash_import_warns() -> None:
    sys.modules.pop("shellfish.libhash", None)
    with pytest.warns(DeprecationWarning, match=r"shellfish\.libhash is deprecated"):
        importlib.import_module("shellfish.libhash")
