"""Mémoire locale des associations de colonnes, sans contenu du projet."""

import json
from .tables import digest
from .semantics import norm, forbidden


def layout(t):
    if (
        t["origin"] != "cellules"
        or t["status"] == "Référence A"
        or forbidden(t["sheet"])
    ):
        return
    hashes = [digest([norm(h), u]) for h, u in zip(t["headers"], t["units"])]
    if len(hashes) != len(set(hashes)) or any(forbidden(h) for h in t["headers"]):
        return
    return digest(sorted(hashes)), hashes


def remember(path, t, lab, metric):
    record = layout(t)
    if not record or metric == lab or t["roles"][metric] == "exclu":
        return False
    code, columns = record
    path.mkdir(exist_ok=True, parents=True)
    (path / (code + ".json")).write_text(
        json.dumps([columns[lab], columns[metric]]), encoding="utf8"
    )
    return True


def apply(path, p):
    if p.get("common") or p.get("prepared") or not path.exists():
        return
    for t in p["tables"]:
        record = layout(t)
        if not record:
            continue
        code, columns = record
        try:
            a, b = json.loads((path / (code + ".json")).read_text(encoding="utf8"))
            lab = columns.index(a)
            metric = columns.index(b)
        except (OSError, TypeError, ValueError):
            continue
        if metric == lab or t["roles"][metric] == "exclu" or metric not in t["nums"]:
            continue
        t.update(label=lab, metric=metric, status="À vérifier", profile=code[:8])
        t["flags"].append("Correspondance locale proposée • vérifier les deux colonnes")
