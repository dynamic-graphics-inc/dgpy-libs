# -*- coding: utf-8 -*-
from __future__ import annotations

from os import path

from shellfish._lib.asyncify import asyncify

__all__ = (
    "exists",
    "getatime",
    "getctime",
    "getmtime",
    "getsize",
    "isdir",
    "isfile",
    "islink",
    "samefile",
    "sameopenfile",
)
join = path.join
exists = asyncify(path.exists)
getatime = asyncify(path.getatime)
getctime = asyncify(path.getctime)
getmtime = asyncify(path.getmtime)
getsize = asyncify(path.getsize)
isdir = asyncify(path.isdir)
isfile = asyncify(path.isfile)
islink = asyncify(path.islink)
samefile = asyncify(path.samefile)
sameopenfile = asyncify(path.sameopenfile)
