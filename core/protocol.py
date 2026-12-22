from .semantics import forbidden, number, norm, NA
from .framing import issues as framing_issues
from .tables import digest, detect
from .semantics import extract
from .reader import read
import json, datetime, copy, uuid


def init(doc):
    return dict(
        version=5,
        uid=uuid.uuid4().hex,
        doc=doc,
        **extract(doc),
        tables=detect(doc),
        common=None,
        log=[],
        step=0,
        register={"B": [], "C": []},
        money={},
        overrides={},
        review=[],
        grid=[],
        measure={},
        approved=False,
        conclusion="",
        trace=[],
        chain={},
        actions={},
        complete=[],
        scores={},
        stats={},
        currency="MAD",
    )


def load_files(files, lang=None, visual=True):
    if not files:
        raise ValueError("Choisissez au moins un document ou collez des données.")
    if len(files)>25 or sum(len(b) for _,b in files)>100*1024**2:
        raise ValueError("Déposer au plus 25 fichiers et 100 Mo par import.")
    docs, skipped = [], []
    for i,(name,b) in enumerate(files):
        try:
            doc=read(name,b,lang,visual=visual)
            if sum(a["count"] for a in docs)+doc["count"] > 300000:
                raise ValueError("Limite cumulée de 300 000 cellules. Scinder le dossier.")
            docs.append(doc)
        except Exception as exc:
            reason = str(exc) if isinstance(exc,ValueError) else "Format illisible, fichier chiffré ou endommagé. Exporter une copie déverrouillée."
            if i==0:
                raise ValueError(f"Référence {name} • {reason}") from exc
            skipped.append(f"Complément ignoré • {name} • {reason}")
    d = docs[0]
    d["warnings"].extend(skipped)
    d["files"] = [{"name": a["name"], "sha": a["sha"]} for a in docs]
    for i, a in enumerate(docs[1:], 2):
        pre = f"D{i} / "
        for s in a["sheets"]:
            s["name"] = pre + s["name"]
        for img in a["images"]:
            img["source"] = pre + img["source"]
        for err in a["issues"]:
            err["feuille"] = pre + err["feuille"]
        for chart in a["charts"]:
            chart["source"] = pre + chart["source"]
        for field in ["sheets", "issues", "images", "charts", "warnings"]:
            d[field].extend(a[field])
        d["count"] += a["count"]
    return init(d)


def gap(p):
    a, b = p["initial"], p["cible"]
    if a is None or b is None:
        return "Écart non calculable"
    delta = b - a
    u = "point(s) de pourcentage" if p["unite"] == "%" else p["unite"]
    return f"Variation visée {delta:+.4g} {u}" + (
        f" ({100 * delta / abs(a):+.2f} % en relatif)" if a else " (base nulle)"
    )


def choose(
    t, lab=None, metric=None, scale=1, unit=None, correction=None, validated=False
):
    if t["status"] == "Référence A" or not validated:
        raise ValueError("Table interdite ou en attente de validation.")
    lab = t["label"] if lab is None else lab
    metric = t["metric"] if metric == None else metric
    if scale not in (1, 100) or (
        scale == 100 and t.get("encoded") and t["encoded"][metric]
    ):
        raise ValueError(
            "Conversion refusée. Les pourcentages formatés sont déjà en points."
        )
    if metric == lab:
        raise ValueError("Distinguer libellé et valeur.")
    if t["roles"][metric] == "exclu":
        raise ValueError(
            "Rang, cible, part et cumul ne sont pas des mesures primaires."
        )
    if not unit:
        unit = t["units"][metric]
    records = []
    dropped = []
    for i, row in enumerate(t["rows"]):
        labval = row[lab]
        v = number(row[metric])
        if correction is not None:
            labval = correction[i]["Libellé"]
            v = number(correction[i]["Valeur"])
        if v is None:
            dropped.append(t["refs"][i][metric])
            continue
        if forbidden(labval):
            raise ValueError("Libellé historique interdit.")
        rec = dict(
            label=str(labval if labval not in (None, "") else NA),
            value=v * scale,
            ref=t["refs"][i][metric],
            extra={},
        )
        for k, h in enumerate(t["headers"]):
            if (
                k in (lab, metric)
                or t["roles"][k] in ("exclu", "libellé")
                or forbidden(h)
            ):
                continue
            x = number(row[k])
            if x is not None and t["roles"][k] != "facteur":
                rec["extra"][h] = x
            elif (
                t["roles"][k] in ("facteur", "temps")
                and row[k] != None
                and not forbidden(row[k])
            ):
                rec["extra"][h] = str(row[k])
        records.append(rec)
    if not records:
        raise ValueError("Aucune mesure exploitable pour cette sélection.")
    return dict(
        id=t["signature"],
        source=t["sheet"] + "!" + t["area"],
        feature=t["headers"][metric],
        label=t["headers"][lab],
        unit=unit,
        role=t["roles"][metric],
        type=t["type"],
        records=records,
        excluded=dropped,
        scale=scale,
    )


def authorize(fields, tables, consent, merge=False):
    if not consent:
        raise ValueError("Valider le périmètre initial.")
    meta = {
        k: fields.get(k)
        for k in (
            "sujet",
            "indicateur",
            "initial",
            "cible",
            "unite",
            "sens",
            "periode",
            "perimetre",
            "formule",
            "contraintes",
            "numerateur",
            "denominateur",
        )
    }
    problems = framing_issues(meta)
    if problems:
        raise ValueError("Cadrage à vérifier : " + " ; ".join(f"{label} — {reason}" for label, reason in problems))
    for key in ("initial", "cible"):
        if meta[key] is not None:
            meta[key] = number(meta[key])
    if len(set(t["id"] for t in tables)) != len(tables):
        raise ValueError("Copie de tableau détectée.")
    if merge and len(tables) > 1:
        if (
            not meta["periode"]
            or not meta["perimetre"]
            or len({(norm(t["feature"]), t["unit"], norm(t["label"])) for t in tables})
            != 1
            or tables[0]["unit"] == NA
        ):
            raise ValueError(
                "Fusion impossible sans même mesure, même unité connue, période et périmètre définis."
            )
        rows = []
        seen = set()
        for j, t in enumerate(tables):
            keys = {digest([r["label"], r["value"], r["extra"]]) for r in t["records"]}
            if keys & seen:
                raise ValueError("Recouvrement possible. Garder les sources séparées.")
            seen.update(keys)
            rows.extend(
                [{**r, "ref": t["source"] + " / " + r["ref"]} for r in t["records"]]
            )
        tables = [
            dict(
                tables[0],
                source=" + ".join(t["source"] for t in tables),
                records=rows,
                excluded=[a for t in tables for a in t["excluded"]],
            )
        ]
    return {"meta": meta, "groups": tables}


def start(p, common):
    if p["common"] == common:
        return
    if p["common"]:
        raise ValueError(
            "Un protocole est déjà actif. Créer une nouvelle session pour le modifier."
        )
    from .analysis import analyse
    import time

    t = time.perf_counter()
    try:
        stats = analyse(common)
    except Exception as exc:
        stats = analyse(dict(common, groups=[]))
        stats["sections"]["Situation initiale"] = (
            "Calcul partiel. Revoir les données. " + str(exc)
        )
        p["doc"]["warnings"].append(
            "Calcul B incomplet. Le coach reste disponible. " + str(exc)
        )
    p.update(common=common, stats=stats, elapsed=time.perf_counter() - t)
    p["register"]["B"] = copy.deepcopy(stats["proposals"])
    p["actions"]["B"] = [
        {
            "Action": r["Action conditionnelle"],
            "Pilote": r["Pilote"],
            "Échéance": r["Échéance"],
            "Statut": "Conditionnelle",
        }
        for r in p["register"]["B"]
    ]
    p["trace"].append(
        dict(
            date=datetime.datetime.now().isoformat(),
            event="Cadrage validé",
            hash=digest(common),
            sources=[t["source"] for t in common["groups"]],
        )
    )


def freeze(p):
    p["frozen"] = digest(
        [
            p["common"],
            p["register"],
            p["log"],
            p["overrides"],
            p["money"],
            p["actions"],
            p["chain"], p.get("m_count",6),
        ]
    )
    p["trace"].append(
        dict(
            date=datetime.datetime.now().isoformat(),
            event="Clôture B/C",
            hash=p["frozen"],
        )
    )


def participant(p):
    # Créer un poste C sans document original, ni résultat de B, ni notes d'évaluation.
    q = init(read("Session_C.txt", b"Session C", visual=False))
    q["common"] = copy.deepcopy(p["common"])
    q["trace"] = [{"hash": digest(q["common"]), "event": "Session C"}]
    q["participant"] = True
    q["currency"] = p["currency"]
    return save(q)


def incorporate(p, b):
    q = restore(b)
    if (
        not q.get("participant")
        or q["common"] != p["common"]
        or p.get("frozen")
        or p.get("participant")
    ):
        raise ValueError("Retour C incompatible avec le cadrage ou la session.")
    if p["chain"].get("C") or p["log"] or p["register"]["C"] or p["money"].get("C") or p["actions"].get("C"):
        raise ValueError(
            "Des contributions C existent déjà. Reprendre une version antérieure."
        )
    if "C" in q["money"] and p["currency"] != q["currency"] and p["money"]:
        raise ValueError(
            "Les deux sessions utilisent des devises différentes. Réconcilier les bilans avant incorporation."
        )
    if "C" in q["money"]:
        p["currency"] = q["currency"]
    p["m_count"] = q.get("m_count",6)
    p["later"] = q.get("later",{})
    for k in ("log", "complete", "step"):
        p[k] = q[k]
    for k in ("actions", "register", "money", "chain", "overrides"):
        if "C" in q[k]:
            p[k]["C"] = q[k]["C"]
    for k in ("Suivi C", "AMDEC C"):
        if k in q.get("extra", {}):
            p.setdefault("extra", {})[k] = q["extra"][k]
    p["trace"].append({"event": "Retour C", "hash": digest(q)})


def save(p):
    return json.dumps(
        {"sha256": digest(p), "project": p},
        ensure_ascii=False,
        allow_nan=False,
        default=str,
    ).encode("utf8")


def restore(b):
    o = json.loads(b)
    p = o["project"]
    if (
        p.get("version") not in (4, 5)
        or o["sha256"] != digest(p)
        or not set(init(read("vide.txt", b"v", visual=False))) <= set(p)
    ):
        raise ValueError("Version ou intégrité du dossier incorrecte.")
    if p["common"] and p["trace"][0]["hash"] != digest(p["common"]):
        raise ValueError("Périmètre modifié.")
    return p
