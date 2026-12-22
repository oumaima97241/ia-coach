"""Récupérations prudentes. Ne reconstruit ni un relevé ni un libellé manquant."""

import re
from collections import defaultdict
from .semantics import forbidden, matrix, norm, number, unit, key, shown, NA
from .reader import addr

BEFORE = r"\b(?:avant|before|initiale?s?|baseline|pre|as.is|قبل)\b"
AFTER = r"\b(?:apres|after|post|finale?s?|to.be|بعد)\b"
PHASE = r"^(?:statut|phase|state|stage|periode|period|moment|etape|situation|مرحلة)$"


def additional(sh, build, runs, role):
    if sh["kind"] != "cellules" or forbidden(sh["name"]):
        return
    rows = matrix(sh)

    def value(i, j):
        return rows.get(i, {}).get(j, {}).get("v")

    def num(i, j):
        return number(value(i, j))

    def label(i, j):
        return norm(value(i, j) or "")

    for band in runs(rows):
        if len(band) < 3:
            continue
        for off, h in enumerate(band[:-2]):
            if not any(
                isinstance(c["v"], str) and c["v"].strip() and number(c["v"]) is None
                for c in rows[h].values()
            ):
                continue
            cols = sorted(rows[h])
            j0 = cols[0]
            if len(cols) > 160:
                continue
            if any(num(h, j) is not None for j in cols):
                continue
            prev = " ".join(label(h - 1, j) for j in rows.get(h - 1, {}))
            if forbidden(prev):
                continue
            before = [j for j in cols if re.search(BEFORE, label(h, j))]
            after = [j for j in cols if re.search(AFTER, label(h, j))]
            phase = [
                j
                for j in cols
                if re.fullmatch(PHASE, label(h, j))
                and (
                    re.search(BEFORE, label(h + 1, j))
                    or re.search(AFTER, label(h + 1, j))
                )
            ]
            if before and after:
                labels = [
                    j
                    for j in cols
                    if j not in before + after
                    and role(label(h, j)) in ("facteur", "libellé", "temps")
                    and not forbidden(label(h, j))
                ]
                use = sorted(labels[:1] + before)
                if not labels:
                    continue
                reason = "Colonnes initiales isolées, colonnes postérieures écartées"
            elif phase:
                use = [
                    j
                    for j in cols
                    if j not in phase
                    and not forbidden(label(h, j))
                    and not re.search(AFTER, label(h, j))
                ]
                reason = "Lignes initiales isolées selon la phase"
            elif (
                len(cols) == 1
                and (
                    unit(label(h, j0))
                    or role(label(h, j0)) in ("mesure", "durée", "taux", "fréquence")
                )
                and not key(label(h, j0))
                and len(rows[h + 1]) == 1
                and len(rows[h + 2]) == 1
                and num(h + 1, j0) != None
                and num(h + 2, j0) != None
            ):
                use = cols
                reason = "Série univariée, identifiant de ligne généré"
            elif (
                len(cols) == 2
                and 1 < cols[1] - j0 <= 4
                and any(
                    role(label(h, j)) in ("libellé", "temps", "facteur") for j in cols
                )
            ):
                use = cols
                reason = "Colonnes séparées par un espace vide"
            else:
                continue
            if len(use) < 2 and len(cols) > 1:
                continue
            if any(
                forbidden(label(h, j)) or key(label(h, j)) in ["Objectif", "Final"]
                for j in use
            ):
                continue
            ids = []
            omitted = []
            invalid = False
            for i in band[off + 1 :]:
                if any(
                    re.search(
                        r"^(total|sous.total|moyenne|sum|commentaire|note)\b",
                        label(i, j),
                    )
                    for j in use
                ):
                    break
                if phase and not re.fullmatch(BEFORE, label(i, phase[0])):
                    omitted.append(i)
                    continue
                if any(forbidden(label(i, j)) for j in use):
                    invalid = True
                    break
                if not any(num(i, j) is not None for j in use):
                    break
                if any(rows[i].get(j, {}).get("formula") for j in use) and (
                    phase or after
                ):
                    invalid = True
                    break
                ids.append(i)
            if invalid or len(ids) < 2:
                continue
            if phase and not omitted:
                continue
            if len(use) == 1:
                col = use[0]
                g = {h: {1: {"v": "Ligne"}, 2: rows[h][col]}}
                for i in ids:
                    g[i] = {1: {"v": addr(i, col)}, 2: rows[i][col]}
                t = build(sh, g, [h] + ids, [1, 2], manual=True)
                if t:
                    t["area"] = addr(h, col) + ":" + addr(ids[-1], col)
                    t["refs"] = [[addr(i, col), addr(i, col)] for i in ids]
            else:
                g = {i: {j: rows[i][j] for j in use if j in rows[i]} for i in [h] + ids}
                t = build(sh, g, [h] + ids, use, manual=True)
            if not t or t["metric"] == None or t["status"] == "Référence A":
                continue
            t["status"] = "À vérifier"
            t["flags"].append(reason)
            t["score"] = min(85, t["score"])
            t["why"] = reason + " • " + t["why"]
            t["recovered"] = True
            t["excluded"].extend("Ligne " + str(i) for i in omitted)
            yield t
