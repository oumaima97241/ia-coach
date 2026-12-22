"""Reconnaissance locale, sans appel à un service. Les valeurs restent en quarantaine."""

import struct, re
from functools import lru_cache
import numpy as np


def emf(b):
    k = 0
    lines = []
    while k + 8 <= len(b):
        op, size = struct.unpack_from("<II", b, k)
        if size < 8 or k + size > len(b):
            break
        if op == 84 and size >= 52:
            n, offset = struct.unpack_from("<II", b, k + 44)
            if offset + n * 2 <= size:
                lines.append(
                    b[k + offset : k + offset + n * 2].decode("utf-16le", "replace")
                )
        k += size
    return "\n".join(lines)


@lru_cache(1)
def engine():
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR(intra_op_num_threads=2, inter_op_num_threads=1)


def scan(im, force=False):
    import cv2

    a = np.array(im.convert("RGB"))
    h, w = a.shape[:2]
    if not force and (w < 320 or h < 155):
        return [], []
    # Une suite de bandes colorées de longueurs variables peut signaler un Pareto.
    mask = ((a.max(2).astype(int) - a.min(2) > 65) & (a.min(2) < 125)).astype("uint8")
    opened = cv2.morphologyEx(
        mask, cv2.MORPH_OPEN, np.ones((3, max(7, w // 50)), np.uint8)
    )
    bands = [
        cv2.boundingRect(c)
        for c in cv2.findContours(opened, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
    ]
    if not force and not any(
        sum(abs(x - X) < 5 and abs(width - W) > 6 for X, Y, W, H in bands) >= 2
        for x, y, width, height in bands[:100]
    ):
        return [], []
    scale = min(2, 2300 / max(h, w))
    out, _ = engine()(
        cv2.resize(a[:, :, ::-1], None, fx=scale, fy=scale), text_score=0.45
    )
    tokens = [
        (
            round(sum(p[0] for p in box) / (4 * scale)),
            round(sum(p[1] for p in box) / (4 * scale)),
            s,
            round(float(score), 3),
        )
        for box, s, score in (out or [])
    ]

    def numeric(s):
        return re.fullmatch(r"\s*[\d .,]+(?:%|€|MAD)?\s*", s)

    tol = max(4, h * 0.013)
    nums = sorted(
        [
            (x, y, s)
            for x, y, s, _ in tokens
            if numeric(s)
            and x > w * 0.17
            and sum(abs(y - Y) < tol and numeric(t) != None for _, Y, t, _ in tokens)
            == 1
        ],
        key=lambda t: t[1],
    )
    rows = []
    hits = 0
    for i, (x, y, s) in enumerate(nums, 1):
        labels = [
            t
            for X, Y, t, _ in tokens
            if X < x and abs(Y - y) < tol and not numeric(t) and len(t) > 1
        ]
        if labels:
            hits += 1
        rows.append([" ".join(labels) if labels else f"Non identifié · barre {i}", s])
    if hits >= 2 and hits >= 0.35 * len(rows) and len(rows) >= 3:
        return tokens, [
            ["Libellé", ("Valeur (%)" if all("%" in r[1] for r in rows) else "Valeur")]
        ] + rows
    return tokens, []


def weekly(tokens):
    """Repérage géométrique conservateur des étiquettes de semaines et de pourcentages."""
    from .semantics import number

    axis = sorted(
        (x, y, s)
        for x, y, s, c in tokens
        if c >= 0.8 and re.fullmatch(r"(?i)(W|S)\s*(0?[1-9]|[1-4]\d|5[0-3])", s)
    )
    if len(axis) < 3 or len(set(a[2] for a in axis)) != len(axis):
        return []
    step = float(np.median(np.diff([x for x, y, s in axis])))
    if (
        step <= 0
        or max(y for x, y, s in axis) - min(y for x, y, s in axis) > step * 0.3
    ):
        return []
    nums = [
        (x, y, s, c)
        for x, y, s, c in tokens
        if re.fullmatch(r"[\d.,]+\s*%", s) and number(s) != None
    ]
    ticks = [
        number(s) for x, y, s, c in nums if x < axis[0][0] - 0.5 * step and c >= 0.85
    ]
    rows = []
    for x, y, week in axis:
        found = [(s, c) for a, b, s, c in nums if abs(a - x) < step * 0.33 and b < y]
        s, c = found[0] if len(found) == 1 else (None, 0)
        if c < 0.85 or (len(ticks) >= 3 and not min(ticks) <= number(s) <= max(ticks)):
            s = None
        rows.append([week, s])
    return (
        [["Semaine", "Valeur (%)"]] + rows
        if sum(r[1] != None for r in rows) >= 3
        else []
    )
