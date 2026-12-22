"""Découpage de la grille creuse et sélection de mesures traçables."""

import re, json, hashlib
from collections import defaultdict, Counter
from .reader import addr
from .semantics import matrix, number, norm, unit, forbidden, NA
from openpyxl.utils import range_boundaries

LABEL = r"\b(defauts?|type|defects?|famille|motif|libelle|designation|categorie|category|cause|failure|fault|reference|label|raison|reason|mode|عيب)\b"
TIME = r"\b(date|period\w*|mois|jour|day|week|sem\w*|month|heure|time stamp|تاريخ)\b"
SKIP = r"\b(rang|rank|id|no|numero|part du|du total|cumul\w*|cumulative|share|target|objectif|goal|cible|seuil|limite|specification)\b"
TOTAL = r"^(?:%\s*)?(?:grand total|sous.total|sub.?total|total|moyenne|average|somme|sum|note|comment\w*|ventes ligne|overall)\b"


def role(h):
    t = norm(h)
    if re.search(r"\b(?:lot|batch|reference)\b", t) and not unit(t):
        return "facteur"
    for k, pat in [
        ("exclu", SKIP),
        ("temps", TIME),
        ("mesure", r"\b(?:avant|before|as.is)\b"),
        ("coût", r"cout|cost|\beur\b|\bmad\b|€|\bdh\b"),
        (
            "durée",
            r"downtime|arret|duree|minutes?|\bmin\b|temps de|cycle time|duration",
        ),
        ("taux", r"%|taux|rate|oee|trs|efficiency|mttr|mtbf"),
        (
            "fréquence",
            r"frequency|frequence|count|pannes|breakdowns|occurr|nombre|qty|quantit|effectif|عدد",
        ),
        ("volume", r"production|produit|output|volume|produced"),
        (
            "mesure",
            r"valeur|value|pression|pressure|temp|vitesse|speed|longueur|diameter|diametre|mesure|measure|mm|poids|utilis|scrap|rebut|loss|perte",
        ),
        ("libellé", LABEL),
        ("facteur", r"machine|shift|equipe|lot|poste|produit"),
    ]:
        if re.search(pat, t):
            return k
    return "autre"


def runs(vals):
    res = []
    for v in sorted(set(vals)):
        if not res or v > res[-1][-1] + 1:
            res.append([])
        res[-1].append(v)
    return res


def digest(o):
    return hashlib.sha256(
        json.dumps(o, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def build(sh, rows, ids, cols, flip=False, manual=False):
    def pos(i, j):
        return addr(j, i) if flip else addr(i, j)

    def val(i, j):
        return rows.get(i, {}).get(j, {}).get("v")

    if len(ids) < 2 or len(cols) < 2:
        return
    i = ids[0]
    first = [val(i, j) for j in cols]
    header = sum(number(v) is not None for v in first) < len(cols) / 2 or any(
        role(h) != "autre" for h in first if isinstance(h, str)
    )
    if manual:
        header = True
    start = int(header)
    if (
        header
        and len(ids) >= 4
        and not any(number(val(ids[1], j)) != None for j in cols)
        and sum(role(val(ids[1], j)) != "autre" for j in cols) >= 1
    ):
        start = 2
    if start >= len(ids):
        return
    headers = []
    seen = Counter()
    for j in cols:
        parts = [str(val(t, j)).strip() for t in ids[:start] if val(t, j) != None]
        h = " · ".join(parts) or f"Champ {pos(i, j)}"
        seen[h] += 1
        headers.append(h if seen[h] == 1 else h + " #" + str(seen[h]))

    def title(t):
        return " ".join(
            str(c["v"])
            for j, c in rows.get(t, {}).items()
            if cols[0] <= j <= cols[-1] and c["v"] is not None
        )

    context = " ".join(title(t) for t in (i - 2, i - 1) if len(rows.get(t, {})) <= 3)
    body = []
    excluded = []
    refs = []
    flags = []
    for t in ids[start:]:
        line = [val(t, j) for j in cols]
        if any(re.search(TOTAL, norm(v)) for v in line[:2] if isinstance(v, str)):
            excluded.append(pos(t, cols[0]))
            continue
        if any(v is not None for v in line):
            body.append(line)
            refs.append([pos(t, j) for j in cols])
    if not body:
        return
    n = len(body)
    indices = list(range(len(cols)))
    roles = list(map(role, headers))
    count = [sum(number(r[k]) != None for r in body) for k in indices]
    scores = [
        (
            6
            if roles[k] == "libellé"
            else 5
            if roles[k] == "temps"
            else 3
            if roles[k] == "facteur"
            else 0
        )
        + (1 - count[k] / n) * 3
        - (6 if roles[k] == "exclu" else 0)
        for k in indices
    ]
    lab = max(indices, key=lambda k: scores[k])
    nums = [
        k
        for k in indices
        if k != lab
        and count[k] >= max(1, 0.4 * n)
        and roles[k] not in ("temps", "exclu", "facteur", "libellé")
    ]

    priority = {
        "durée": 8,
        "fréquence": 7,
        "mesure": 6,
        "coût": 6,
        "taux": 5,
        "volume": 3,
    }
    metric = (
        max(nums, key=lambda k: priority.get(roles[k], 1) + count[k] / n)
        if nums
        else None
    )
    src = sh["name"]
    txt = norm(" ".join([src, context, *headers]))
    ocr = sh["kind"] == "Pareto OCR"
    blocked = forbidden(txt) or any(
        forbidden(v) for r in body for v in r if isinstance(v, str)
    )
    if re.search(
        "ultimate goal|target setting|project target|situation actuelle.*target|\bobjectif\b|\btarget\b",
        txt,
    ) or any(re.match("target|ultimate goal|objectif", norm(r[lab])) for r in body):
        blocked = True
    kind = "Autres mesures"
    for label, pat in [
        ("Actions", "countermeasure|responsable|responsible|action plan"),
        ("Résultats", "step ?6|apres|after|resultats"),
        ("Objectifs", "target|objectif|ultimate goal"),
        ("Pareto", "pareto|cumul|defaut|defect|libelle"),
        ("Maintenance", "panne|arret|breakdown|downtime|mttr"),
        ("Coûts", "cost|cout|\bdh\b|\beur\b"),
        ("Mesures dimensionnelles", "mm|diametre|longueur"),
        ("Procédé", "pressure|pression|machine|temperature"),
        ("Production", "production|produced|rendement|trs|oee|output"),
        ("Historique", "mois|week|semaine|date|period"),
    ]:
        if re.search(pat, txt):
            kind = label
            break
    if ocr:
        kind = "Pareto OCR"
    if metric is None and kind != "Actions" and not manual:
        return
    if not manual and n < 2 and not (header and any(k != "autre" for k in roles)):
        return
    units = []
    for k, j in enumerate(cols):
        us = set(
            filter(
                None,
                [unit(headers[k])]
                + [
                    ("%" if rows.get(t, {}).get(j, {}).get("pct") else unit(val(t, j)))
                    for t in ids[start:]
                    if number(val(t, j)) != None
                ],
            )
        )
        if (
            not us
            and re.fullmatch("[ws] *[0-9]{1,2}", norm(headers[k]))
            and unit(context)
        ):
            us.add(unit(context))
        if len(us) > 1:
            flags.append("Unités multiples • " + headers[k])
        units.append(
            "/".join(sorted(us)) or ("occurrences" if roles[k] == "fréquence" else NA)
        )
    if metric is not None:
        if units[metric] == "%" and any(
            abs(number(r[metric]) or 0) > 100 for r in body
        ):
            flags.append("Pourcentage supérieur à 100 en valeur absolue")
        if count[metric] != n:
            flags.append("Mesures non numériques ou manquantes")
        if units[metric] == "%" and all(
            not rows.get(t, {}).get(cols[metric], {}).get("pct")
            and "%" not in str(val(t, cols[metric]))
            for t in ids[start:]
        ):
            flags.append("Vérifier fraction ou points de %")
    if ocr:
        flags.append(
            f"OCR • {sum(str(r[lab]).startswith(NA) for r in body)} libellés absents. Relecture requise."
        )
    if sh["kind"] == "cache graphique" and sh.get("historical"):
        blocked = True
    if sh["kind"] == "cache graphique":
        flags.append("Cache potentiellement ancien ou dupliqué")
    if any(
        "!" in str(rows.get(t, {}).get(j, {}).get("formula", ""))
        for t in ids[start:]
        for j in cols
    ):
        flags.append("Formules liées à une autre feuille")
    missing = sum(v is None or v == "" for row in body for v in row)
    score = round(
        20 * header
        + 20 * min(n / 3, 1)
        + 30 * (count[metric] / n if metric != None else 0)
        + 15 * (roles[lab] in ("temps", "libellé", "facteur"))
        + 15 * (metric != None and roles[metric] != "autre")
    )
    if ocr:
        score = min(75, score)
    initial = bool(
        re.search(r"\b(initial\w*|baseline|before|avant|step ?[12]|current|gap)\b", txt)
    )
    status = (
        "Référence A"
        if blocked or metric == None
        else "Initial proposé"
        if initial and score >= 65 and not flags and sh["kind"] == "cellules"
        else "À vérifier"
    )
    why = f"{n} lignes, {sum(r != 'autre' for r in roles)} en-têtes reconnus"
    if metric != None:
        why += f", {count[metric]}/{n} valeurs numériques dans « {headers[metric]} »"
    return dict(
        sheet=src,
        area=pos(ids[0], cols[0]) + ":" + pos(ids[-1], cols[-1]),
        origin=sh["kind"],
        direction="Horizontal" if flip else "Vertical",
        headers=headers,
        roles=roles,
        encoded=[
            any(
                rows.get(t, {}).get(j, {}).get("pct") or "%" in str(val(t, j))
                for t in ids[start:]
            )
            for j in cols
        ],
        units=units,
        rows=body,
        refs=refs,
        label=lab,
        metric=metric,
        nums=nums,
        type=kind,
        score=score,
        status=status,
        why=why,
        flags=flags,
        missing=missing,
        excluded=excluded,
        context=context,
        signature=digest(sorted([list(map(str, r)) for r in body])),
    )


def detect(d):
    tables = []
    seen = set()
    for sh in d["sheets"]:
        if sh["kind"] not in ("cellules", "cache graphique", "Pareto OCR"):
            continue
        grid = matrix(sh)
        for rr in runs(grid):
            for cc in runs(j for i in rr for j in grid[i]):
                # La séparation en bandes s'effectue avant l'évaluation des deux orientations.
                sub = defaultdict(dict)
                for i in rr:
                    for j, c in grid[i].items():
                        if cc[0] <= j <= cc[-1]:
                            sub[i][j] = c
                for band in runs(sub):
                    if len(band) < 2 or len(cc) < 2:
                        continue
                    parts = []
                    for i in band:
                        if len(sub[i]) < 2 and not any(
                            number(c["v"]) != None for c in sub[i].values()
                        ):
                            if parts and parts[-1]:
                                parts.append([])
                            continue
                        if not parts:
                            parts = [[]]
                        if (
                            len(parts[-1]) >= 3
                            and all(number(c["v"]) == None for c in sub[i].values())
                            and sum(role(c["v"]) != "autre" for c in sub[i].values())
                            >= 2
                            and any(number(c["v"]) != None for c in sub[i - 1].values())
                        ):
                            parts.append([])
                        parts[-1].append(i)
                    for ids in parts:
                        if len(ids) < 2:
                            continue
                        for cols in runs(j for i in ids for j in sub[i]):
                            if len(cols) < 2 or len(cols) * len(ids) > 1200000:
                                if len(cols) > 1:
                                    d["warnings"].append(
                                        "Bloc trop étendu • " + sh["name"]
                                    )
                                continue
                            choices = [build(sh, sub, ids, cols)]
                            if len(cols) >= 3 and len(ids) <= 150:
                                tr = defaultdict(dict)
                                for i in ids:
                                    for j, c in sub[i].items():
                                        if cols[0] <= j <= cols[-1]:
                                            tr[j][i] = c
                                choices.append(build(sh, tr, cols, ids, True))
                            opts = [t for t in choices if t]
                            if not opts:
                                continue
                            if any(
                                forbidden(str(c.get("v")))
                                or re.search(
                                    r"\b(?:target|objectif|ultimate goal)\b",
                                    norm(c.get("v")),
                                )
                                for row in ids[:2]
                                for j, c in sub[row].items()
                                if cols[0] <= j <= cols[-1]
                            ):
                                for candidate in opts:
                                    candidate["status"] = "Référence A"
                            if (
                                choices[0]
                                and sum(
                                    bool(re.fullmatch("[ws] *[0-9]{1,2}", norm(a)))
                                    for a in choices[0]["headers"]
                                )
                                >= 2
                            ):
                                opts = [choices[0]]
                            t = max(
                                opts,
                                key=lambda x: (
                                    x["score"]
                                    + 5 * (x["direction"] == "Vertical")
                                    + 20
                                    * (
                                        x["roles"][0] == "temps"
                                        and x["direction"] == "Horizontal"
                                        and len(ids) < len(cols)
                                    )
                                ),
                            )
                            if t["signature"] in seen:
                                t["flags"].append("Copie probable")
                                t["status"] = "Référence A"
                            if t["origin"] == "cellules":
                                seen.add(t["signature"])
                            tables.append(t)
    from .recovery import additional

    signatures = {t["signature"] for t in tables if t["status"] != "Référence A"}
    for sh in d["sheets"]:
        for t in additional(sh, build, runs, role):
            if t["signature"] not in signatures:
                tables.append(t)
                signatures.add(t["signature"])
    return sorted(
        tables,
        key=lambda t: (
            t["status"] == "Référence A",
            t["status"] != "Initial proposé",
            t["origin"] == "cache graphique",
            not t.get("recovered", False) and t["origin"] != "Pareto OCR",
            -t["score"],
        ),
    )


def manual(sh, area, flip=False):
    c, r, v, u = range_boundaries(area.upper())
    if not all([r, c, u, v]) or (u - r + 1) * (v - c + 1) > 300000:
        raise ValueError("Plage invalide ou trop grande")
    g = matrix(sh)
    rr = list(range(r, u + 1))
    cc = list(range(c, v + 1))
    if flip:
        g = {j: {i: g.get(i, {}).get(j, {}) for i in rr} for j in cc}
        rr, cc = cc, rr
    t = build(sh, g, rr, cc, flip, True)
    if not t:
        raise ValueError("Plage vide ou sans ligne de données")
    return t
