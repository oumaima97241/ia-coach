from io import BytesIO, StringIO
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
import json, zipfile, csv, re, base64, os
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from .semantics import HEAD
from .coach import synthesis, diagrams, focus
from . import causes


def dump(o):
    return json.dumps(o, ensure_ascii=False, default=str, indent=2)


def sheet(p, v):
    if v == "A":
        return {**p["history"],**p.get("overrides",{}).get("A",{})}
    data = dict(p["stats"]["sections"] if v == "B" else synthesis(p))
    data.update(p["overrides"].get(v, {}))
    if p["register"][v]:
        data[HEAD[3]] += "\n" + "\n".join(" · ".join(f"{k} — {value}" for k,value in row.items() if value) for row in p["register"][v])
    if p["actions"].get(v):
        data[HEAD[5]] += "\n" + "\n".join(" · ".join(f"{k} — {value}" for k,value in row.items() if value) for row in p["actions"][v])
    if p["money"].get(v):
        data[HEAD[8]] += "\n" + p["currency"] + "\n" + dump(p["money"][v])
    return data


def map6(p, v):
    f, c = diagrams(p, v)
    return causes.merge(p, f, c) if v == "C" else p["chain"].get(v, (f, c))


def as_rows(obj):
    if isinstance(obj, list) and all(isinstance(v, dict) for v in obj):
        return obj
    return (
        [{"Champ": k, "Contenu": v} for k, v in obj.items()]
        if isinstance(obj, dict)
        else [{"Contenu": obj}]
    )


def datasets(p):
    data = {}
    for v in "ABC":
        data["Fiche " + v] = as_rows(sheet(p, v))
        if v != "A":
            f, c = map6(p, v)
            data[f"{len(f)}M " + v] = as_rows(f)
            data["Pourquoi " + v] = [
                {"Rang": j + 1, "Mécanisme": a} for j, a in enumerate(c)
            ]
            data["Investigation " + v] = p["register"][v]
            data["Actions " + v] = p["actions"].get(v, [])
    for k in (
        "log",
        "grid",
        "scores",
        "measure",
        "money",
        "trace",
        "common",
        "evidence",
        "sources",
        "review",
        "extra",
        "simulation",
        "conclusion",
        "currency",
    ):
        data[k] = as_rows(p.get(k, {}))
    data["Détail groupes"] = as_rows(p["stats"].get("groups", []))
    data["Anomalies"] = p["doc"]["issues"]
    data["Graphiques"] = p["doc"]["charts"]
    data["Identité"] = as_rows(p["meta"])
    data["Fichiers"] = p["doc"].get("files", [])
    data["Cellules"] = [
        dict(Feuille=s["name"], Adresse=a, **c)
        for s in p["doc"]["sheets"]
        for a, c in s["cells"].items()
    ]
    for i, g in enumerate(p["stats"].get("groups", [])):
        data[f"Statistiques {i + 1}"] = as_rows(g["stats"])
        data[f"Pareto {i + 1}"] = g["pareto"]
        data[f"ML {i + 1}"] = as_rows(g["ml"])
        data[f"Mesures {i + 1}"] = p["common"]["groups"][i]["records"]
    return data


def safe(x):
    if x is None:
        return ""
    if isinstance(x, (float, int)):
        return x
    s = re.sub(
        r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", x if isinstance(x, str) else dump(x)
    )
    if s.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + s
    return s


def tables(p):
    book = Workbook()
    book.remove(book.active)
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, rows in datasets(p).items():
            if not rows:
                continue
            ws = book.create_sheet(name)
            keys = list(dict.fromkeys(k for r in rows for k in r))
            s = StringIO()
            writer = csv.writer(s, delimiter=";")
            writer.writerow(keys)
            ws.append(keys + ["Segment"])
            ws.freeze_panes = "A2"
            for cell in ws[1]:
                cell.fill = PatternFill("solid", fgColor="132B55")
                cell.font = Font(bold=True, color="FFFFFF")
                ws.column_dimensions[cell.column_letter].width = 32
            for r in rows:
                values = [safe(r.get(k)) for k in keys]
                writer.writerow(values)
                cnt = max(
                    [1]
                    + [(len(v) + 29999) // 30000 for v in values if isinstance(v, str)]
                )
                for i in range(cnt):
                    ws.append(
                        [
                            safe(v[i * 30000 : (i + 1) * 30000])
                            if isinstance(v, str)
                            else v
                            for v in values
                        ]
                        + [f"{i + 1}/{cnt}"]
                    )
            ws.auto_filter.ref = ws.dimensions
            z.writestr(name + ".csv", s.getvalue().encode("utf-8-sig"))
    out = BytesIO()
    book.save(out)
    return out.getvalue(), buf.getvalue()


def pdf(p, v):
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
    except ImportError:
        arabic_reshaper = None
        get_display = lambda t: t

    def display(t):
        return (
            get_display(arabic_reshaper.reshape(t))
            if arabic_reshaper and re.search("[\u0600-\u06ff]", t)
            else t
        )

    font = "Helvetica"
    bold = "Helvetica-Bold"
    for folder, f, boldfile in [
        ("/usr/share/fonts/truetype/dejavu", "DejaVuSans.ttf", "DejaVuSans-Bold.ttf"),
        (
            os.path.join(os.getenv("WINDIR", "C:/Windows"), "Fonts"),
            "arial.ttf",
            "arialbd.ttf",
        ),
    ]:
        if (Path(folder) / f).exists():
            font = "Nexus"
            bold = "NexusBold"
            pdfmetrics.registerFont(TTFont(font, str(Path(folder) / f)))
            pdfmetrics.registerFont(TTFont(bold, str(Path(folder) / boldfile)))
            break
    buf = BytesIO()
    w, h = landscape(A3)
    c = canvas.Canvas(buf, pagesize=(w, h))
    navy = "#10254a"
    teal = {"A": "#2355c9", "B": "#007773", "C": "#b94929", "ABC": "#3e53af"}[v]

    def rect(x, y, W, H, clr):
        c.setFillColor(HexColor(clr))
        c.roundRect(x, y, W, H, 7, fill=1, stroke=0)

    def line(x, y, t, size=11, color=navy, strong=False):
        c.setFillColor(HexColor(color))
        c.setFont(bold if strong else font, size)
        c.drawString(x, y, display(str(t)))

    def wrap(t, width, size=10):
        for part in str(t).splitlines() or [""]:
            acc = ""
            for word in re.findall(r"\S+\s*|\s+", part):
                if acc and pdfmetrics.stringWidth(acc + word, font, size) > width:
                    yield acc
                    acc = ""
                for char in word:
                    if pdfmetrics.stringWidth(acc + char, font, size) > width:
                        yield acc
                        acc = ""
                    acc += char
            yield acc

    def panel(x, y, W, H, title, t):
        rect(x, y, W, H, "#ffffff")
        line(x + 15, y + H - 26, title, 13, teal, True)
        lines = list(wrap(str(t or "Non renseigné")[:2000], W - 30, 10.8))
        limit = int((H - 52) / 15)
        if len(lines) > limit or len(str(t)) > 2000:
            lines = lines[: limit - 1] + ["… Détail en annexe"]
        for j, s in enumerate(lines):
            line(x + 15, y + H - 49 - j * 15, s, 10.8)

    title = {
        "A": "Expert humain • référence",
        "B": "IA classique • propositions",
        "C": "IA coach • participant",
        "ABC": "Comparaison des méthodes",
    }[v]
    subject = (p.get("common") or {"meta": p["suggest"]})["meta"][
        "sujet"
    ] or "Dossier industriel"

    def page(sub):
        if c.getPageNumber() > 1 or getattr(c, "_nexus", False):
            c.showPage()
        c._nexus = True
        rect(0, 0, w, h, "#edf2fa")
        rect(0, h - 85, w, 85, navy)
        line(
            30,
            h - 29,
            "A3 NEXUS / " + title,
            13,
            "#83ece4",
            True,
        )
        line(30, h - 60, next(wrap(subject, 960, 17)), 17, "#ffffff")
        line(
            30,
            17,
            sub
            + "   •   "
            + (
                "Dossier clôturé"
                if p.get("frozen")
                and (
                    v == "A"
                    or (v == "C" and len(p["complete"]) == 7)
                    or (v == "B" and len(p["review"]) == 9)
                    or (v == "ABC" and p["scores"])
                )
                else "Brouillon"
            )
            + "   •   Validation humaine requise",
            10,
        )
        line(w - 80, 17, str(c.getPageNumber()), 10, teal, True)

    if v == "ABC":
        blocks = {
            k: dump(p["scores"].get(k, {})) if p["scores"] else "Aucune note validée"
            for k in "ABC"
        }
        blocks.update({k + " • Mesures": dump(p["measure"].get(k, {})) for k in "ABC"})
        blocks.update(
            {
                "Grille": dump(p["grid"]),
                "Hypothèses de simulation": dump(p.get("simulation", {})),
                "Conclusion": p["conclusion"],
            }
        )
    else:
        blocks = sheet(p, v)
    if v=="A":
        import re as _re
        def readable(text):
            rows=[]
            for line_text in text.splitlines():
                line_text=_re.sub(r"^\[[^]]+\]\s*", "", line_text)
                line_text=_re.sub(r"(^|\| )([A-Z]{1,3}\d+) ",r"\1",line_text)
                if line_text and not _re.search(r"PROCESS IMPROVEMENT METHODOLOGY|Gap Analysis - GAP|STEP \d+[: ]|^STEP \d+$",line_text,_re.I):
                    rows.append(line_text)
            return "\n".join(rows) or text
    page("Synthèse A3 • contenu intégral en annexe")
    groups = (p.get("stats") or {}).get("groups", [])
    ranked = [g for g in groups if g.get("pareto")]
    primary = next((g for g in ranked if "pareto" in g["source"].lower()), ranked[0] if ranked else None)
    if v != "ABC":
        summary = [("01 Cadrage", blocks.get(HEAD[0])), ("02 Situation initiale", blocks.get(HEAD[1])), ("03 Objectif", blocks.get(HEAD[2])), ("04 Causes et preuves", blocks.get(HEAD[3])), ("05 Contremesures / Plan d’action", "\n".join(str(blocks.get(k) or "") for k in HEAD[4:6])), ("06 Vérification", blocks.get(HEAD[6])), ("07 Standardisation", blocks.get(HEAD[7])), ("08 Bilan financier", blocks.get(HEAD[8])), ("09 Pareto initial", "")]
    else:
        summary = list(blocks.items())[:9]
    for i, (k, t) in enumerate(summary):
        if v=="A" and t:
            t=readable(t)
        x, y = 28 + (i % 3) * 380, h - 312 - (i // 3) * 229
        if v != "ABC" and i == 8 and primary:
            rect(x,y,368,216,"#ffffff")
            line(x+15,y+190,k,13,teal,True)
            for j,r in enumerate(primary["pareto"][:5]):
                yy=y+155-j*29
                line(x+12,yy,next(wrap(r["Libellé"],140,8)),8)
                rect(x+158,yy-3,max(1,135*r["Valeur"]/(primary["pareto"][0]["Valeur"] or 1)),12,teal)
                line(x+298,yy,f"{r['Valeur']:.5g}",8)
            line(x+12,y+12,"Unité : "+str(primary["unit"]),8)
        elif v != "ABC" and i == 2:
            meta=p.get("common",{}).get("meta",{})
            initial,target=meta.get("initial"),meta.get("cible")
            if isinstance(initial,(int,float)) and isinstance(target,(int,float)) and min(initial,target)>=0:
                panel(x,y+70,368,146,k,t or "Non renseigné")
                rect(x,y,368,65,"#ffffff")
                scale=max(initial,target,1e-9)
                for j,(label,val) in enumerate((("Initial",initial),("Cible",target))):
                    yy=y+42-j*24
                    line(x+12,yy,label,10)
                    rect(x+75,yy-3,max(1,190*val/scale),12,teal if j else "#8ca4c6")
                    line(x+273,yy,f"{val:.4g} {meta.get('unite','')}",9)
            else:
                panel(x,y,368,216,k,t or "Non renseigné")
        else:
            panel(x,y,368,216,k,t or "Non renseigné")
    if v in ("A", "B", "C"):
        if v == "A":
            f, chain = p.get("chain", {}).get("A", ({k:"Non documenté dans la fiche historique" for k in causes.M[:5]}, ["Non documenté"]*5))
        else:
            f, chain = map6(p, v)
        f={k:f.get(k,"Non documenté — à examiner") for k in causes.M[:5]}
        chain=(list(chain)+["Non documenté — à vérifier"]*5)[:5]
        page("Ishikawa et 5 Pourquoi • les pistes restent à vérifier")
        line(32, 710, f"Ishikawa   /   {len(f)}M", 18, teal, True)
        if v == "C":
            line(260, 711, "Piste = hypothèse du coach à tester    •    Réponse = propos du participant    •    Vérifier chaque lien avant de conclure.", 11)
        c.setStrokeColor(HexColor(teal))
        c.setLineWidth(2)
        c.line(45, 495, 966, 495)
        for j, (key, txt) in enumerate(f.items()):
            x = 40 + j % 3 * 290
            y = 542 if j < 3 else 283
            panel(x, y, 271, 156, key, txt)
            c.line(x + 130, 542 if j < 3 else 439, x + 206, 495)
        topic=focus(p["common"]) if p.get("common") else subject
        panel(945, 445, 218, 100, "Effet étudié", causes.effect(p,topic) if v=="C" else topic)
        line(32, 249, "5 Pourquoi", 17, teal, True)
        if v == "C":
            line(200, 250, "Chaîne proposée pour discussion. Si un maillon est réfuté, revoir les suivants.", 11)
        for j, t in enumerate(chain[:5]):
            panel(30 + j * 229, 54, 218, 184, f"Pourquoi {j + 1}", t)
            if j<4:
                xx=248+j*229
                c.setStrokeColor(HexColor(teal)); c.line(xx,145,xx+10,145); c.line(xx+6,149,xx+10,145); c.line(xx+6,141,xx+10,145)
        blocks.update(
            {
                "Ishikawa": "\n".join(f"{k} : {t}" for k,t in f.items()),
                "5 Pourquoi": "\n".join(f"{i+1}. {t}" for i,t in enumerate(chain)),
                "Périmètre initial": dump((p.get("common") or {}).get("meta",{})),
            }
        )
        if v == "C":
            blocks["Dialogue"] = "\n\n".join(f"Question : {e.get('question','')}\nRéponse : {e.get('answer','')}" for e in p["log"])
        if p.get("extra", {}).get("AMDEC " + v):
            blocks["AMDEC"] = dump(p["extra"]["AMDEC " + v])
        if v == "C" and p.get("extra", {}).get("Suivi C"):
            blocks["Suivi déclaré"] = dump(p["extra"]["Suivi C"])
        if v == "B":
            blocks["Statistiques"] = dump(p["stats"]["groups"])
        for g in ranked:
            if not g["pareto"]:
                continue
            page(
                "Pareto initial • dix premiers postes • parts des seules valeurs retenues"
            )
            line(35, 705, next(wrap(g["source"], 990, 12)), 12, navy, True)
            for j, r in enumerate(g["pareto"][:10]):
                y = 650 - 56 * j
                line(34, y, next(wrap(r["Libellé"], 295)), 10)
                rect(
                    348,
                    y - 7,
                    max(1, 500 * r["Valeur"] / (g["pareto"][0]["Valeur"] or 1)),
                    23,
                    teal,
                )
                line(
                    872,
                    y,
                    f"{r['Valeur']:.5g} {g['unit']}    |    cumul {r['Cumul (%)']:.2f} %",
                )
            blocks["Pareto • " + g["source"]] = "\n".join(f"{r['Libellé']} : {r['Valeur']:.5g} {g['unit']} ; cumul {r['Cumul (%)']:.2f} %" for r in g["pareto"])
    if v=="A" and p["overrides"].get("A"):
        for key in p["overrides"]["A"]:
            if p["history"].get(key):
                blocks["Source initiale • "+key]=p["history"][key]
    if v == "A":
        for im in p["doc"]["images"]:
            if "example" in im["source"].casefold():
                continue
            page("Visuel source • vérifier le périmètre et les annotations")
            line(35, 710, next(wrap(im["source"], 1000)), 10)
            c.drawImage(
                ImageReader(BytesIO(base64.b64decode(im["png"]))),
                40,
                52,
                w - 80,
                626,
                preserveAspectRatio=True,
                mask="auto",
            )
    blocks["Sujet intégral"] = subject
    if v == "ABC":
        blocks["Finances • " + p["currency"]] = dump(p["money"])
    page("Annexes • sources et contenu intégral")
    y = 720
    for k, t in blocks.items():
        if y < 92:
            page("Annexes • suite")
            y = 720
        line(34, y, next(wrap(k, 870, 12)), 12, teal, True)
        y -= 23
        for part in wrap(t or "Non renseigné", w - 84):
            if y < 46:
                page("Annexes • suite")
                y = 720
            line(34, y, part, 10)
            y -= 14
        y -= 15
    c.save()
    return buf.getvalue()
