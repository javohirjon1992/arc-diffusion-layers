"""Registry of reference transforms and ARC parameter sets."""
from __future__ import annotations

import json
import os

from .transforms import Transform, existing_transforms, ARCParams, arc_forward

_HERE = os.path.dirname(os.path.abspath(__file__))
REC_PATH = os.path.join(_HERE, "recommended.json")


def load_recommended():
    """Load schedules indexed by their recorded identifiers."""
    if not os.path.exists(REC_PATH):
        return {}
    with open(REC_PATH, encoding="utf-8") as f:
        data = json.load(f)
    out = {}
    for item in data:
        p = ARCParams(item["n"], item["m"], item["R"], item["D"], item.get("profile", ""))
        out[f"{p.profile}-{p.N}-{p.n}"] = dict(p=p, bn=item.get("bn_str"), nib=item.get("nib_str"),
                                             byte=item.get("byte_str"), note=item.get("note", ""))
    return out


def arc_transform(p: ARCParams, note=""):
    return Transform(f"arc_{p.profile}_{p.N}_{p.n}", f"{p.short()} ({p.n}×{p.m})", "Proposed in this work",
                     p.N, arc_forward(p), "proposed", p.n, note or p.label(), params=p)


def all_transforms(include_large=True):
    T = existing_transforms()
    if not include_large:
        T = [t for t in T if t.N <= 64]
    rec = load_recommended()
    order = {"F": 0, "L": 1, "S": 2}
    for key, r in sorted(rec.items(), key=lambda kv: (kv[1]["p"].N, order.get(kv[1]["p"].profile, 9))):
        p = r["p"]
        if not include_large and p.N > 64:
            continue
        T.append(arc_transform(p))
    return T
