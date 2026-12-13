"""Native branch-number routines and compiler interface."""
from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
import tempfile

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_lib = None


def lib():
    global _lib
    if _lib is not None:
        return _lib or None
    os.makedirs("_build",exist_ok=True)
    src = os.path.join(_HERE, "fastbn.c")
    ext = ".dll" if os.name == "nt" else ".so"
    out = os.path.join(os.path.abspath("_build"), "arc_fastbn" + ext)
    try:
        if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(src):
            cc = shutil.which("gcc") or shutil.which("cc") or shutil.which("clang")
            if not cc:
                _lib = False
                return None
            subprocess.run([cc, "-O3", "-march=native", "-shared", "-fPIC", "-o", out, src], check=True,
                           capture_output=True)
        L = ctypes.CDLL(out)
        for f in (L.bn_bits,):
            f.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
            f.restype = ctypes.c_int
        L.bn_cells.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]
        L.bn_cells.restype = ctypes.c_int
        _lib = L
        return L
    except Exception as exc:
        raise RuntimeError("Native build failed") from exc


def min_sum_bits(cols_np: np.ndarray, maxw: int, cur_best: int = 0):
    L = lib()
    a = np.ascontiguousarray(cols_np, dtype=np.uint64)
    return L.bn_bits(a.ctypes.data, a.shape[0], a.shape[1], maxw, cur_best)


def min_sum_cells(cols_np: np.ndarray, s: int, maxw: int, cur_best: int = 0):
    L = lib()
    a = np.ascontiguousarray(cols_np, dtype=np.uint64)
    return L.bn_cells(a.ctypes.data, a.shape[0], a.shape[1], s, maxw, cur_best)
