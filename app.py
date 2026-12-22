"""Interface Streamlit locale. Tout résultat partagé passe par la validation du dossier."""

import os, io, base64, uuid, zipfile, datetime, re
from pathlib import Path
from html import escape
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from core.reader import safezip
from core import causes, formats
from core.reprise import recover_c, attach_c
from core.coach import diagrams
from core.semantics import HEAD, NA, number, norm
from core.framing import issues as framing_issues
from core.protocol import (
    participant,
    incorporate,
    init,
    load_files,
    choose,
    authorize,
    start,
    save,
    restore,
    freeze,
    gap,
    digest,
)
from core.tables import manual
from core.analysis import FIELDS, STATUS, M, validate, spc
from core.coach import (
    ask,
    missing,
    generate,
    payload,
    evaluate,
    STEPS,
    synthesis,
    focus,
)
from core.evaluation import finance, COST, METRICS, default_grid, compare
from core.reports import pdf, tables, sheet, map6, dump

st.set_page_config(
    page_title="A3 NEXUS | Lean 5.0", page_icon=":material/insights:", layout="wide"
)
root = Path(__file__).parent
from core import profiles, document_ai
from core.vision import weekly, scan
from PIL import Image

local_storage = os.environ.get("NEXUS_LOCAL") == "1"
profile_path = root / "archives" / "profils"
ss = st.session_state
NAV = [
    "Accueil",
    "Import intelligent",
    "Diagnostic de lecture",
    "Dossier industriel",
    "A · Expert humain",
    "B · IA classique",
    "C · IA coach",
    "Investigation",
    "Analyse financière",
    "Comparaison",
    "Exports A3",
    "Historique",
    "Paramètres",
]
st.markdown(
    """<style>
/* Lean 5.0 — ivoire, bleu encre, laiton et vert industriel. */
.block-container{max-width:1320px;padding:3.4rem 3rem 5rem}
h1,h2,h3{letter-spacing:-.035em}
h1{font-weight:720}
[data-testid=stMetric],[data-testid=stVerticalBlockBorderWrapper],[data-testid=stExpander]{background:#fff;border-radius:15px;border:1px solid #e0ddd3}
[data-testid=stMetric]{padding:16px 19px;border-top:3px solid #ae8950;box-shadow:0 6px 18px #0d23360a}
[data-testid=stMetricValue]{font-weight:700;font-size:1.65rem;font-variant-numeric:tabular-nums}
[data-testid=stSidebar]{background:#fffdf8;border-right:1px solid #e4dfd3}
[data-testid=stSidebar] [role=radiogroup]{gap:.25rem}
[data-testid=stSidebar] [role=radiogroup] label{padding:7px 10px;border-radius:8px}
[data-testid=stSidebar] [role=radiogroup] label:has(input:checked){background:#e6efed;color:#155e56;font-weight:650}
.nexus-brand{padding:10px 3px 14px;border-bottom:1px solid #ded9cd;margin-bottom:9px}
.nexus-brand strong{font-size:1.45rem;letter-spacing:-.055em;color:#142b40}
.nexus-brand small{display:block;color:#73644e;font-size:.76rem;margin-top:3px}
.banner{position:relative;isolation:isolate;padding:42px 36px;border-radius:20px;background:linear-gradient(125deg,#0d2235,#163e4a 100%);color:#f6f3e9;margin-bottom:14px;overflow:hidden;border:1px solid #b99b68;box-shadow:0 12px 35px #102a3920}
.banner::after{content:"";position:absolute;inset:0;z-index:-1;background:repeating-linear-gradient(90deg,transparent 0 47px,#fff1 48px,transparent 49px),repeating-linear-gradient(0deg,transparent 0 47px,#fff1 48px,transparent 49px);mask-image:linear-gradient(90deg,transparent 35%,black)}
.banner h1{color:#fffdf4;font-weight:750;font-size:clamp(2.1rem,4vw,3.6rem);padding:9px 0;line-height:1.14}
.banner span{color:#dfc58b}.banner small{letter-spacing:1.8px;font-size:.74rem;color:#dfc58b;font-weight:700}
.banner p{font-size:1.05rem;line-height:1.6;max-width:48ch;color:#e3ece9;margin:8px 0 0}
.card{padding:22px 21px;background:#fff;border:1px solid #dfdacf;border-top:3px solid var(--tone);border-radius:13px;min-height:172px;box-shadow:0 5px 16px #1728350a}
.card b{color:var(--tone);font-size:.76rem;letter-spacing:.07em}.card h3{padding:8px 0;color:#172f44;font-size:1.22rem}.card p{margin:0;color:#526171;line-height:1.45}
.stButton button,.stDownloadButton button{border-radius:8px;font-weight:650;min-height:42px;transition:box-shadow .15s}
.stButton button:hover,.stDownloadButton button:hover{box-shadow:0 3px 10px #143a4020}
.st-key-chatpanel{max-width:920px;margin:auto}
.filelabel{font-size:.8rem;letter-spacing:.08em;font-weight:750}.filetitle{font-weight:700;font-size:1.25rem}
.st-key-chatbox [data-testid=stText]{font-size:1rem;line-height:1.5}
@media(max-width:750px){.block-container{padding:3.2rem 1rem}.banner{padding:24px}.banner svg{display:none}.card{min-height:0}}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}
</style>""",
    unsafe_allow_html=True,
)


def go_to(i):
    ss.jump = NAV[i]
    st.rerun()


def activate(project, i=2):
    for k in list(ss):
        if k.startswith(("w_", "dyn_", "api_")):
            del ss[k]
    if i == 2 and local_storage:
        profiles.apply(profile_path, project)
    ss.project = project
    ss.sid = uuid.uuid4().hex[:8]
    ss.pop("outputs", None)
    for name in ("documents_key","pdfs","three"):
        ss.pop(name,None)
    go_to(i)


if "jump" in ss:
    ss.menu = ss.pop("jump")
p = ss.get("project")
locked = bool(p and p.get("frozen"))
common = p and p["common"]
participant_mode = p and p.get("participant", False)


def kk(s):
    return "w_" + ss.get("sid", "") + str(s)


def data(rows, **kw):
    if len(rows):
        df = pd.DataFrame(rows)
        try:
            st.dataframe(df, hide_index=True, width="stretch", **kw)
        except (ImportError, TypeError, ValueError):
            st.caption("Aperçu texte limité à 100 lignes. Vérifiez l’installation de PyArrow.")
            st.text(df.head(100).to_string(index=False))

def editable(df, **kw):
    try:
        return st.data_editor(df, **kw)
    except ImportError:
        import json
        st.caption("Édition de secours en JSON. Pour rétablir la grille, réinstallez PyArrow.")
        text = st.text_area("Lignes du tableau",df.to_json(orient="records",force_ascii=False),key="raw_"+kw["key"])
        try:
            return pd.DataFrame(json.loads(text), columns=df.columns)
        except (TypeError, ValueError):
            st.warning("Vérifiez la syntaxe JSON. Les anciennes valeurs sont conservées.")
            return df


def notice(t):
    st.info(t, icon=":material/info:")


def metrics(d):
    for col, (k, v) in zip(st.columns(len(d)), d.items()):
        col.metric(k, "—" if v is None else v)


import itertools

plot_ids = itertools.count()


def graph(fig):
    fig.update_layout(
        margin=dict(l=12, r=12, t=30, b=12),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font_color="#18365f",
        colorway=["#254c77", "#16776a", "#ae8950"],
    )
    st.plotly_chart(fig, width="stretch", key=f"chart_{next(plot_ids)}")


def demos():
    x = sorted((root / "exemples").glob("*.xlsx"))
    choice = st.selectbox(
        "Classeur de démonstration", x, format_func=lambda a: a.stem.replace("_", " ")
    )
    if choice and st.button("Ouvrir la démonstration", type="primary"):
        activate(load_files([(choice.name, choice.read_bytes())]))


def backup():
    st.download_button(
        "Sauvegarder le projet",
        save(p),
        "NEXUS_projet.json",
        "application/json",
        icon=":material/save:",
    )


def upload():
    st.caption("Placez la fiche de référence en premier. 40 Mo maximum par fichier.")
    fs = st.file_uploader("Classeur, tableau ou document", accept_multiple_files=True)
    with st.expander("Options de lecture"):
        mode = st.selectbox(
            "Lecture des images",
            [
                "Pareto automatique • hors ligne",
                "OCR étendu • RapidOCR",
                "Tesseract • français et anglais",
                "Tesseract • arabe",
                "Sans OCR",
            ],
        )
    selected = {}
    for i, file in enumerate(fs or []):
        if not file.name.lower().endswith(".zip"):
            continue
        try:
            with safezip(file.getvalue()) as archive:
                docs = [m.filename for m in archive.infolist() if not m.is_dir()
                        and 0<m.file_size<=40*1024**2 and not m.filename.startswith("__MACOSX")
                        and not Path(m.filename).name.startswith(("~$","._"))
                        and Path(m.filename).suffix.lower()[1:] in formats.KNOWN]
            if not docs:
                st.warning("Aucun document compatible dans " + file.name)
            selected[i]=st.multiselect("Documents dans "+file.name,docs,default=docs[:1],key="zip"+str(i)+digest(docs))
        except (zipfile.BadZipFile, ValueError):
            st.warning("Archive illisible, chiffrée ou trop volumineuse. Extraire les documents utiles sur le poste.")
            selected[i]=[]
    with st.expander("Saisie par copier-coller"):
        txt = st.text_area(
            "Ou coller une description et des mesures (tabulations ou point-virgule)",
            height=100,
        )
    if p:
        notice(
            "Un nouvel import ouvre une autre session. Sauvegardez le projet actuel si vous souhaitez le reprendre."
        )
    if st.button(
        "Lire les documents", type="primary", disabled=not (fs or txt.strip())
    ):
        with st.spinner("Inspection des cellules, formes, images et graphiques…"):
            lang = [None, "auto", "fra+eng", "ara", None][
                [
                    "Pareto automatique • hors ligne",
                    "OCR étendu • RapidOCR",
                    "Tesseract • français et anglais",
                    "Tesseract • arabe",
                    "Sans OCR",
                ].index(mode)
            ]
            files = []
            for i,file in enumerate(fs or []):
                if i not in selected:
                    files.append((file.name,file.getvalue()))
                elif selected[i]:
                    with safezip(file.getvalue()) as archive:
                        if len(selected[i])>25 or sum(archive.getinfo(m).file_size for m in selected[i])>100*1024**2:
                            raise ValueError("Limiter la sélection à 25 documents et 100 Mo décompressés.")
                        files.extend((m,archive.read(m)) for m in selected[i])
            if txt.strip():
                files.append(("Notes.txt", txt.encode()))
            activate(load_files(files, lang, mode != "Sans OCR"))
    with st.expander("Essayer un exemple"):
        demos()


def table_name(i):
    t = p["tables"][i]
    return f"{t['sheet']}  ·  {t['area']}  ·  {len(t['rows'])} obs.  ·  {t['status']}"


def preview(t):
    st.caption(
        f"{t['type']} · {t['direction']} · Confiance structurelle {t['score']}/100 · {t['why']}"
    )
    st.write(" • ".join(f"{h} ({u})" for h, u in zip(t["headers"], t["units"])))
    st.caption(
        f"{t['missing']} valeurs absentes • {len(t['excluded'])} lignes de synthèse ou commentaires exclus. "
        + " · ".join(t["flags"])
    )
    if "OCR" in t["origin"]:
        for im in p["doc"]["images"]:
            if im["source"] in t["sheet"]:
                st.image(base64.b64decode(im["png"]), caption=im["source"])
    data(pd.DataFrame(t["rows"], columns=t["headers"]).astype(str))


def document_panel():
    if common or p.get("prepared") or ss.get("provider","Règles locales")=="Règles locales":
        return
    with st.expander("Assistance IA facultative • identifier le KPI et sa cible"):
        mode = ss.get("provider", "Règles locales")
        if mode == "Règles locales":
            st.caption(
                "La lecture locale fonctionne déjà. Pour demander un second avis sur des cellules ambiguës, configurez Ollama ou OpenAI dans Paramètres."
            )
            return
        sheets = [sh for sh in p["doc"]["sheets"] if sh["kind"] == "cellules"]
        if not sheets:
            return
        sh = sheets[
            st.selectbox(
                "Feuille à interpréter",
                range(len(sheets)),
                format_func=lambda i: sheets[i]["name"],
            )
        ]
        opts = document_ai.options(sh)
        picks = st.multiselect(
            "Sélectionner les intitulés et leurs valeurs",
            list(opts),
            format_func=lambda k: f"{k} · {opts[k]}",
            max_selections=64,
        )
        cells = {k: opts[k] for k in picks}
        st.caption(
            "Données transmises à "
            + mode
            + " avec la consigne de repérer les adresses du sujet, du KPI, de son unité et des deux valeurs. Retirez tout contenu confidentiel ou historique."
        )
        st.json(cells)
        key = kk("api_" + digest([cells, sh["name"], mode, ss.get("model", "")]))
        consent = st.checkbox("J’autorise cette demande à " + mode, key=key + "ok")
        if st.button(
            "Proposer les correspondances", disabled=not consent or len(cells) < 2
        ):
            ss[key] = document_ai.interpret(
                cells, ss.get("model", ""), ss.get("token", ""), mode, consent
            )
        if ss.get(key):
            suggestions = ss[key]
            data([{"Champ": k, **v} for k, v in suggestions.items()])
            fields = st.multiselect(
                "Champs à reprendre", list(suggestions), key=key + "fields"
            )
            if st.button("Reprendre la sélection", disabled=not fields):
                for k in fields:
                    r = suggestions[k]
                    p["suggest"][k] = r["valeur"]
                    p.setdefault("lectures", {})[k] = [
                        mode,
                        sh["name"] + "!" + r["adresse"],
                        r["lecture"],
                    ]
                go_to(3)


def diagnostic():
    d = p["doc"]
    sheets = [s for s in d["sheets"] if s["kind"] in ("cellules", "graphique")]
    metrics(
        {
            "Feuilles": len(sheets),
            "Cellules renseignées": sum(
                1
                for s in sheets
                for c in s["cells"].values()
                if c["v"] is not None and str(c["v"]).strip()
            ),
            "Erreurs et caches absents": len(d["issues"]),
            "Blocs détectés": len(p["tables"]),
        }
    )
    if st.button("Ouvrir le dossier industriel", type="primary"):
        go_to(3)
    issues=list(dict.fromkeys(d["warnings"]+p["remarks"]))
    for msg in issues:
        if msg.startswith("Complément ignoré"):
            st.warning(msg)
    if issues:
        with st.expander(f"Points de lecture à vérifier ({len(issues)})"):
            for msg in issues:
                st.text(msg)
    document_panel()
    if p["tables"]:
        with st.expander("Tableaux détectés"):
            data(
                [
                    {"Source": t["sheet"], "Plage": t["area"], "Type": t["type"],
                     "Statut": t["status"], "Confiance /100": t["score"],
                     "N": len(t["rows"]), "Manquants": t["missing"]}
                    for t in p["tables"]
                ]
            )
        with st.expander("Examiner un tableau"):
            i = st.selectbox("Source", range(len(p["tables"])), format_func=table_name)
            preview(p["tables"][i])
    else:
        notice(
            "Aucun bloc numérique reconnu. Le dossier et le coach restent accessibles."
        )
    with st.expander("Paramètres, erreurs et formules"):
        data(p["evidence"])
        data(d["issues"])
        st.caption("Fichiers et empreintes")
        st.json(d.get("files", []), expanded=False)
        st.caption(
            "Si une formule n’a pas de cache, ouvrez une copie de confiance dans Excel, macros et mises à jour de liens désactivées. Recalculez, enregistrez en XLSX et réimportez."
        )
    with st.expander("Feuilles, cellules et récupération manuelle"):
        if d["sheets"]:
            s = d["sheets"][
                st.selectbox(
                    "Feuille ou objet",
                    range(len(d["sheets"])),
                    format_func=lambda j: d["sheets"][j]["name"],
                )
            ]
            st.write(
                s["state"], s["kind"], str(len(s["merges"])) + " fusions"
            )
            if s["objects"]:
                st.json(s["objects"], expanded=False)
            data(
                pd.DataFrame(
                    [{"Adresse": a, **c} for a, c in s["cells"].items()]
                ).astype(str)
            )
            if not common:
                area = st.text_input("Plage avec en-têtes", placeholder="H20:K40")
                flip = st.checkbox("Transposer la plage")
                if st.button("Ajouter la plage"):
                    p["tables"].append(manual(s, area, flip))
                    st.rerun()
    with st.expander("Graphiques et images de la référence"):
        data(d["charts"])
        if d["images"]:
            im = d["images"][
                st.selectbox(
                    "Visuel",
                    range(len(d["images"])),
                    format_func=lambda j: d["images"][j]["source"],
                )
            ]
            st.image(base64.b64decode(im["png"]))
            if (
                not common
                and not p.get("prepared")
                and st.button("Rechercher une série hebdomadaire sur cette image")
            ):
                if not im.get("tokens"):
                    im["tokens"] = scan(
                        Image.open(io.BytesIO(base64.b64decode(im["png"]))), True
                    )[0]
                series = weekly(im["tokens"])
                if not series:
                    st.warning("Aucune série hebdomadaire en % suffisamment lisible.")
                else:
                    from core.reader import addr

                    sh = {
                        "name": "Semaines · " + im["source"],
                        "kind": "Série OCR",
                        "cells": {
                            addr(i, j): {"v": v}
                            for i, row in enumerate(series, 1)
                            for j, v in enumerate(row, 1)
                        },
                    }
                    t = manual(sh, "A1:B" + str(len(series)))
                    if t["status"] != "Référence A" and all(
                        g["signature"] != t["signature"] for g in p["tables"]
                    ):
                        t.update(
                            status="À vérifier",
                            type="Série hebdomadaire OCR",
                            score=min(70, t["score"]),
                        )
                        t["flags"].append(
                            "Lectures ambiguës écartées. Vérifier semaine, origine et unité."
                        )
                        p["tables"].append(t)
                    data(pd.DataFrame(series[1:], columns=series[0]))
                    st.caption(
                        "Contrôlez la série dans le dossier. Une valeur vide correspond à une lecture incertaine."
                    )
            if im.get("tokens"):
                data(
                    pd.DataFrame(
                        im["tokens"], columns=["X", "Y", "Lecture", "Confiance"]
                    )
                )


def show_meta(meta):
    st.subheader(meta.get("sujet") or "Dossier industriel")
    unit=meta.get("unite","")
    metrics({"Indicateur":meta.get("indicateur") or "—",
             "Valeur initiale":str(meta["initial"])+" "+unit if meta.get("initial") is not None else "—",
             "Objectif":str(meta["cible"])+" "+unit if meta.get("cible") is not None else "—"})
    with st.expander("Périmètre et calcul"):
        for name,label in [("perimetre","Périmètre"),("periode","Période"),("formule","Calcul"),("numerateur","Numérateur"),("denominateur","Dénominateur"),("contraintes","Contraintes")]:
            if meta.get(name):
                st.text(label+" · "+str(meta[name]))
        st.caption(gap(meta))


def dossier():
    if common:
        show_meta(common["meta"])
        with st.container(horizontal=True):
            if st.button("Ouvrir le coach",type="primary"):
                go_to(6)
            if st.button("Exports A3"):
                go_to(10)
        if not participant_mode and not locked and not p['log']:
            with st.expander("Reprendre mes réponses depuis un PDF C"):
                source=st.file_uploader("Fiche C NEXUS avec journal",type="pdf",key=kk("old_c"))
                if source:
                    same=st.checkbox("Je confirme que le PDF correspond au même problème, aux mêmes données et à la même cible.")
                    if st.button("Importer les réponses",disabled=not same):
                        attach_c(p,source.getvalue())
                        go_to(6)
        if common["groups"]:
            with st.expander("Mesures validées"):
                for g in common["groups"]:
                    st.caption(g["source"])
                    data(g["records"])
        if not locked and not participant_mode:
            with st.expander("Créer une session C isolée"):
                st.caption(
                    "Sur un autre poste, restaurer ce fichier depuis Historique. Il contient uniquement le cadrage et les tables validées. Le participant sauvegarde ensuite sa session et rend le JSON."
                )
                st.download_button(
                    "Extraire le dossier participant", participant(p), "Session_C.json"
                )
                ret = st.file_uploader("Retour de la session C", type="json")
                if ret and st.button("Incorporer la session"):
                    incorporate(p, ret.getvalue())
                    st.rerun()
        if (
            not locked
            and not participant_mode
            and st.button("Créer une nouvelle session à partir de la source")
        ):
            activate(init(p["doc"]), 3)
        return
    if p.get("prepared"):
        ready = p["prepared"]
        show_meta(ready["meta"])
        for t in ready["groups"]:
            with st.expander(
                t["source"] + " · " + str(len(t["records"])) + " observations"
            ):
                data(t["records"])
        if st.button("Lancer l’étude", type="primary"):
            start(p, ready)
            p.pop("prepared")
            go_to(3)
        if st.button("Modifier le dossier"):
            p.pop("prepared")
            st.rerun()
        return
    s = p["suggest"].copy()
    st.caption("Cadrez le problème et la cible. Les conclusions historiques restent dans A ; B et C travaillent sur les informations initiales validées.")
    if p.get("lectures"):
        st.caption("Propositions IA reprises et cellules sources")
        st.json(p["lectures"])
    if p.get("revision"):
        st.caption(
            "Revérifiez les choix de colonnes, conversions et corrections de lignes avant de valider à nouveau."
        )
    with st.expander("Compléter la fiche d’identité du projet"):
        with st.form("metadata"):
            meta = {
                k: st.text_input(k, p["meta"].get(k, ""), placeholder=NA)
                for k in [
                    "Projet",
                    "Pilote",
                    "Équipe",
                    "Département",
                    "Machine",
                    "Ligne",
                    "Produit",
                    "Référence",
                    "Processus",
                    "Période",
                    "Début",
                    "Fin",
                ]
            }
            if st.form_submit_button("Enregistrer les précisions"):
                for k, value in meta.items():
                    if value and value != p["meta"].get(k):
                        p["meta"][k] = value
                        p["sources"][k] = [11, "Saisie du préparateur"]
                st.success(
                    "Identité mise à jour. Le périmètre partagé se valide en dessous."
                )
    if p["remarks"]:
        with st.expander("Vérifications de lecture"):
            for msg in p["remarks"]:
                st.text(msg)
    with st.expander("Identification et provenance"):
        data(
            [
                dict(Champ=k, Valeur=str(v), Source=p["sources"][k][1])
                for k, v in p["meta"].items()
            ]
        )
        data(p["evidence"])
        st.caption("Les noms des personnes restent dans la référence A.")
    s["sujet"] = st.text_input(
        "Description initiale, sans conclusion historique", s["sujet"], key=kk("framing_sujet")
    )
    a, b, c = st.columns([2, 1, 1])
    s["indicateur"] = a.text_input("Indicateur", s["indicateur"], key=kk("framing_indicateur"))
    s["unite"] = b.text_input("Unité du KPI", s["unite"], key=kk("framing_unite"))
    s["sens"] = c.selectbox(
        "Sens", ["↓", "↑", "≈", "?"], index=["↓", "↑", "≈", "?"].index(s["sens"]) if s["sens"] in ["↓", "↑", "≈", "?"] else 3, key=kk("framing_sens")
    )
    a, b = st.columns(2)
    for x, k, title in [
        (a, "initial", "Situation initiale"),
        (b, "cible", "Objectif commun"),
    ]:
        s[k] = x.number_input(
            title,
            value=None if s[k] is None else float(s[k]),
            format="%.5f",
            key=kk("framing_"+k),
            placeholder=NA,
        )
    st.caption(gap(s))
    if (
        s["initial"] is not None
        and s["cible"] is not None
        and (
            (s["sens"] == "↓" and s["initial"] < s["cible"])
            or (s["sens"] == "↑" and s["initial"] > s["cible"])
        )
    ):
        st.warning(
            "Sens de progression incompatible avec les valeurs. Vérifiez la cible."
        )
    with st.expander("Périmètre, période et calcul"):
        s["formule"] = st.text_input("Définition et formule à confirmer", s["formule"], key=kk("framing_formule"))
        for k, h in [
            ("perimetre", "Périmètre"),
            ("periode", "Période initiale"),
            ("numerateur", "Numérateur"),
            ("denominateur", "Dénominateur"),
            ("contraintes", "Contraintes connues"),
        ]:
            s[k] = st.text_input(h, s.get(k, ""), placeholder=NA, key=kk("framing_"+k))
    p["suggest"] = s.copy()
    st.subheader("Mesures initiales")
    opts = [i for i, t in enumerate(p["tables"]) if t["status"] != "Référence A"]
    default = [i for i in opts if p["tables"][i]["status"] == "Initial proposé"]
    if default:
        default += [
            i
            for i in opts
            if i not in default
            and p["tables"][i]["origin"] == "cellules"
            and p["tables"][i]["type"] == "Pareto"
            and "pareto" in norm(p["tables"][i]["sheet"])
            and "step2" in norm(p["tables"][i]["sheet"]).replace(" ", "")
        ]
    if not default and opts:
        default = opts[:1]
    if "selection" in p:
        default = [i for i in p["selection"] if i in opts]
    picks = (
        st.multiselect(
            "Sources proposées • retirer tout tableau douteux",
            opts,
            default=default,
            format_func=table_name,
            key=kk("framing_tables"),
        )
        if opts
        else []
    )
    p["selection"] = picks
    if not picks:
        notice(
            "Cadrage qualitatif. Le coach peut commencer sans tableau et B indiquera les mesures à collecter."
        )
    memories = []
    mappings = {}
    chosen = []
    valid = True
    for i in picks:
        t = p["tables"][i]
        headers = t["headers"]
        previous = p.get("mappings", {}).get(str(i), {})
        with st.expander(table_name(i), expanded=t["status"]=="À vérifier"):
            preview(t)
            a, b, c = st.columns(3)
            lab = a.selectbox(
                "Libellé",
                range(len(headers)),
                index=previous.get("lab", t["label"]),
                format_func=headers.__getitem__,
                key=kk("lab" + str(i)),
            )
            m = b.selectbox(
                "Mesure",
                range(len(headers)),
                index=previous.get("m", t["metric"]),
                format_func=headers.__getitem__,
                key=kk("met" + str(i)),
            )
            if lab == m or t["roles"][m] == "exclu":
                st.warning(
                    "Choisissez deux colonnes distinctes et une mesure primaire."
                )
                valid = False
                continue
            if (lab, m) != (previous.get("lab"), previous.get("m")):
                previous = {}
            encoded = bool(t.get("encoded") and t["encoded"][m])
            u = c.text_input(
                "Unité de mesure",
                previous.get("u", t["units"][m]),
                key=kk(f"unit{i}_{m}"),
            )
            if encoded:
                st.caption(
                    "Des pourcentages sont déjà exprimés en points. Corrigez les éventuelles fractions brutes ligne par ligne."
                )
            if local_storage and profiles.layout(t) and st.checkbox(
                "Mémoriser ces colonnes sur ce poste lors de la validation",
                key=kk(f"mem{i}"),
            ):
                memories.append((t, lab, m))
            scale = (
                100
                if st.checkbox(
                    "Fraction brute à convertir en points de %",
                    key=kk(f"scale{i}_{m}"),
                    value=previous.get("scale") == 100 and not encoded,
                    disabled=encoded,
                )
                else 1
            )
            corr = None
            if "OCR" in t["origin"] or st.checkbox(
                "Corriger les mesures",
                value=bool(previous.get("corr")),
                key=kk("corr" + str(i)),
            ):
                corr = editable(
                    pd.DataFrame(
                        previous.get("corr")
                        or [
                            {
                                "Libellé": str(r[lab]) if r[lab] != None else NA,
                                "Valeur": number(r[m]),
                            }
                            for r in t["rows"]
                        ]
                    ),
                    hide_index=True,
                    key=kk(f"ed{i}_{lab}_{m}"),
                ).to_dict("records")
            if corr:
                corr = [
                    {"Libellé": str(x["Libellé"] or NA), "Valeur": number(x["Valeur"])}
                    for x in corr
                ]
            mappings[str(i)] = dict(lab=lab, m=m, u=u, scale=scale, corr=corr)
            if u == "%" and "Pareto" in t["type"]:
                total = (
                    sum((number(r["Valeur"]) or 0) for r in corr)
                    if corr
                    else sum(number(r[m]) or 0 for r in t["rows"])
                )
                st.warning(
                    f"Somme des contributions affichées {total * scale:.5g} %. Contrôler période, référence et dénominateur commun. Ce total ne remplace pas le taux global."
                )
            if t["status"] == "À vérifier" and not st.checkbox(
                "J’ai vérifié la source, les valeurs et leur antériorité.",
                key=kk("ok" + str(i)),
            ):
                valid = False
            else:
                try:
                    chosen.append(choose(t, lab, m, scale, u, corr, True))
                except ValueError as exc:
                    st.warning(f"Tableau à corriger : {exc} Vous pouvez aussi le retirer du cadrage.")
                    valid = False
    p["mappings"] = mappings
    if not valid:
        st.caption("Ouvrez les tableaux à vérifier et confirmez les mesures.")
    merge = len(chosen) > 1 and st.checkbox(
        "Fusionner les séries compatibles et disjointes après vérification des périmètres"
    )
    ok = st.checkbox(
        "Je valide les informations initiales et la cible disponible. Aucun résultat, coût réalisé, diagnostic causal ou choix historique ne figure dans ces données."
    )
    problems = framing_issues(s)
    if problems:
        for label, reason in problems:
            st.warning(f"{label} — {reason}")
        st.caption("Corrigez les champs signalés ou placez les conclusions dans la fiche A. Les autres saisies sont conservées.")
    if st.button(
        "Valider le dossier",
        type="primary",
        disabled=not (ok and valid and not problems),
    ):
        try:
            ready = authorize(s, chosen, ok, merge)
        except ValueError as exc:
            st.warning(str(exc))
            return
        for entry in memories:
            profiles.remember(profile_path, *entry)
        p.update(
            prepared=ready,
            suggest=s.copy(),
            selection=picks,
            revision=True,
            mappings=mappings,
        )
        go_to(3)


def show_sections(sections):
    for i, (title, t) in enumerate(sections.items()):
        with st.expander(title, expanded=i == 0):
            st.text(t or "Non renseigné")


def blind():
    if not common:
        notice("Validez le périmètre dans Dossier industriel, avec ou sans tableau.")
        st.stop()


def classical():
    blind()
    st.caption("Les hypothèses restent à vérifier sur le terrain.")
    for i, (g, r) in enumerate(zip(common["groups"], p["stats"]["groups"])):
        st.subheader(g["source"])
        s = r["stats"]
        metrics(
            {
                "N": int(s["count"]),
                "Moyenne": round(s["mean"], 5),
                "Médiane": round(s["50%"], 5),
                "Écart-type": round(s["std"], 5) if "std" in s else None,
            }
        )
        if r["pareto"]:
            df = pd.DataFrame(r["pareto"])
            fig = go.Figure(go.Bar(x=df["Libellé"], y=df["Valeur"], name=g["unit"]))
            fig.add_scatter(
                x=df["Libellé"],
                y=df["Cumul (%)"],
                name="Cumul (%)",
                yaxis="y2",
                line_color="#ec6943",
            )
            fig.update_layout(
                yaxis2=dict(overlaying="y", side="right", range=[0, 105]),
                legend_orientation="h",
            )
            graph(fig)
            st.caption(
                "Parts relatives aux valeurs retenues. Pour des taux, seule une base commune permet de les interpréter comme contributions."
            )
        for k, loss in r.get("costs", {}).items():
            with st.expander("Pareto des coûts • " + k):
                data(loss)
                graph(px.bar(pd.DataFrame(loss), x="Libellé", y="Coût"))
        with st.expander("Distribution, profils et contrôles statistiques"):
            st.json(s)
            df = pd.DataFrame(g["records"])
            graph(px.histogram(df, x="value"))
            graph(
                px.line(
                    df,
                    x="label",
                    y="value",
                    markers=True,
                    labels={"label": g["label"], "value": g["feature"]},
                )
            )
            st.json(r["ml"])
            st.caption(
                "Corrélations de Spearman exploratoires. Valeurs p brutes, sans correction de multiplicité. Vérifier indépendance et facteurs de confusion."
            )
            for name, rows in r["by"].items():
                st.write(name)
                data(rows)
            if not locked:
                valid = st.checkbox(
                    "Mesures individuelles continues, ordonnées, indépendantes, procédé stable et normalité vérifiée",
                    key=kk("stable" + str(i)),
                )
                if valid:
                    lo = st.number_input(
                        "Spécification basse", value=None, key=kk("low" + str(i))
                    )
                    hi = st.number_input(
                        "Spécification haute", value=None, key=kk("hi" + str(i))
                    )
                    res = spc(df.value, lo, hi, valid)
                    if res:
                        fig = px.line(df, y="value", markers=True)
                        for h in ("LIC", "LSC", "centre"):
                            fig.add_hline(y=res[h], line_dash="dash")
                        graph(fig)
                        st.json(res)
                        p.setdefault("extra", {})[g["source"]] = res
                    else:
                        st.warning(
                            "Carte I non calculable. Minimum 25 valeurs, dispersion non nulle."
                        )
    show_sections(p["stats"]["sections"])
    if not locked:
        p["review"] = st.multiselect(
            "Rubriques relues par l’ingénieur", HEAD, p["review"], key=kk("review")
        )


def coach():
    blind()
    from core import guided as gd
    steps=gd.TITLES
    log=p['log']
    step=p['step']
    toolkey=kk("tool_"+str(step))
    def jump_to(j):
        p["step"]=j
        ss.pop(toolkey,None)
        ss.pop(kk("open_point"),None)
        st.rerun()

    def review():
        ids=[i for i,e in enumerate(log) if e['step']==step]
        if not ids:
            st.caption("Aucune réponse à cette étape.")
            return
        j=st.selectbox("Réponse à revoir",ids[::-1],format_func=lambda i:f"{i+1} · {log[i]['question'][:94]}",key=kk("revoir"+str(step)))
        entry=log[j]
        st.caption(entry["question"])
        if locked:
            st.text(entry["answer"])
            return
        rev=st.text_area("Votre réponse",entry["answer"],key=kk("rev"+str(j)+digest(entry)))
        if st.button("Enregistrer la correction",type="primary",disabled=rev.strip()==entry["answer"]):
            e=gd.parse(p,step,rev,entry.get("asked"),entry.get("field"),log[:j])
            if e["flags"]:
                st.warning(e["flags"][0])
            else:
                gd.record(p,e,entry['question'],entry.get("mode","local"),replace=j)
                ss[toolkey]="Dialogue"
                st.rerun()

    def switch_tool(name):
        ss[toolkey]=name
        ss.pop(kk("open_point"),None)
        st.rerun()

    st.markdown("""<style>
    .block-container{max-width:1020px;padding-top:3.7rem}
    .st-key-chatbox{background:white;border:1px solid #dfe7f3;border-radius:20px;padding:clamp(15px,2.6vw,32px);box-shadow:0 7px 22px #243f7510}
    .st-key-chatpanel .stButton button{min-height:2.2rem}
    .coachTitle{display:flex;gap:12px;align-items:center;margin-bottom:4px}
    .coachTitle strong{color:#142b50;font-size:1.55rem;letter-spacing:-.6px}
    .badgeC{background:#17695e;color:white;border-radius:11px;font-weight:700;padding:6px 13px}
    .question{font-size:clamp(1.15rem,2vw,1.43rem);font-weight:600;letter-spacing:-.02em;color:#132f56;line-height:1.42;margin:2px 0 9px;overflow-wrap:anywhere}
    .progress52{display:flex;gap:6px;margin:3px 0 6px}
    .progress52 i{flex:1;height:5px;border-radius:6px;background:#dce5f4}
    .progress52 .done{background:#0b917e}.progress52 .current{background:#ae8950}
    .response52{background:#e9f2ef;border-radius:14px 14px 3px 14px;padding:10px 15px;margin-left:auto;color:#17493f;font-size:.95rem;width:fit-content;max-width:88%;overflow-wrap:anywhere}
    .topic52{font-size:.92rem;color:#526989;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
    .prompt52{font-size:.77rem;font-weight:700;color:#17695e;letter-spacing:.09em}
    .st-key-chatpanel [data-testid="stChatInput"]{border:1px solid #d5e2dc;background:#f8fcfa;border-radius:15px}
    .filelabel{font-size:.8rem;letter-spacing:.08em;font-weight:750}.filetitle{font-weight:700;font-size:1.25rem}
.block-container{padding-top:3.8rem;max-width:1230px}.st-key-chatpanel{max-width:920px;margin:auto}
[data-testid=stSidebar] [role=radiogroup]{gap:2px}
[data-testid=stSidebar] [role=radiogroup] label{padding:5px 9px}
.st-key-chatbox [data-testid=stText]{font-size:1rem;line-height:1.5}
</style>""",unsafe_allow_html=True)
    with st.container(key="chatpanel"):
        st.markdown('<div class="coachTitle"><span class="badgeC">C</span><strong>IA coach</strong></div>',unsafe_allow_html=True)
        topic=focus(common)
        st.markdown(f'<div class="topic52" title="{escape(topic)}">{escape(topic)}</div>',unsafe_allow_html=True)
        bars=''.join('<i class="'+('current' if i==step else 'done' if i in p['complete'] else '')+'"></i>' for i in range(7))
        st.markdown(f'<div class="progress52">{bars}</div>',unsafe_allow_html=True)
        left,right=st.columns([3,2],vertical_alignment="center")
        with left:
            option=st.selectbox("Étape",range(7),index=step,
                format_func=lambda j:f"{j+1}/7  ·  {steps[j]}" + ("  ✓" if j in p["complete"] else ""),
                key=kk('stage_'+str(step)+'_'+str(len(p["complete"]))),label_visibility="collapsed")
            if option!=step:
                jump_to(option)
        own=[e for e in log if e['step']==step]
        tool=ss.get(toolkey,'Dialogue')
        if locked:
            tool='Lecture'
        with right:
            if tool not in ('Dialogue','Lecture'):
                if st.button("Retour au dialogue",icon=":material/arrow_back:",width="stretch"):
                    switch_tool('Dialogue')
            elif own and not locked:
                if st.button(f"Mes réponses ({len(own)})",icon=":material/history:",width="stretch"):
                    switch_tool("Réponses")
            elif locked:
                st.caption("Étude clôturée")
        if locked:
            with st.container(key="chatbox"):
                review()
        elif tool=='Réponses':
            with st.container(key="chatbox"):
                review()
        elif tool in ('Ishikawa','5 Pourquoi'):
            cause_tool(tool,gd,switch_tool)
        else:
            active,later=gd.queue(p,step)
            asked=ss.get(kk("open_point"))
            if asked not in active+later:
                asked=active[0] if active else None
            with st.container(key="chatbox"):
                if asked:
                    if own:
                        answer=own[-1]["answer"]
                        st.markdown(f'<div class="response52">{escape(answer)}</div>',unsafe_allow_html=True)
                    shortkey=kk("short"+str(step)+asked)
                    q=gd.question(p,step,asked,ss.get(shortkey,False))
                    mode=ss.get("provider","Règles locales")
                    source="local"
                    if mode!="Règles locales":
                        ctx=payload(common,step,log,ss.get("level","Intermédiaire"))
                        ctx.update(suggestion_locale=q,point=asked, donnees_initiales=common.get("groups",[]))
                        key=kk("q"+digest([ctx,mode]))
                        with st.expander("Coach génératif · "+mode):
                            st.json(ctx,expanded=False)
                            if st.button("Autoriser cet envoi à "+mode):
                                try:
                                    ss[key]=generate(ctx,ss.get("model",""),ss.get("token",""),mode,True)
                                except Exception:
                                    st.warning("Service indisponible. La question locale reste disponible.")
                        if key in ss:
                            candidate=ss[key]
                            from core.expert import metric_kind
                            if metric_kind(common["meta"])=="quality" and re.search(r"\bmttr\b|temps moyen de r[ée]paration",candidate,re.I):
                                pass  # conserver la question locale alignée sur le KPI
                            else:
                                q,source=candidate,mode
                    if step==2 and common['meta'].get('cible') is not None:
                        meta=common['meta']
                        st.caption(f"Objectif validé · {str(meta['cible']).replace('.',',')} {meta['unite']}")
                    st.markdown(f'<div class="question">{escape(q)}</div>',unsafe_allow_html=True)
                    raw=st.chat_input("Votre réponse…",key=kk("reply"+str(step)+asked))
                    act=gd.intent(raw) if raw else None
                    with st.container(horizontal=True):
                        simpler=st.button("Reformuler",icon=":material/refresh:",key=kk("easier"))
                        skip=st.button("Plus tard",icon=":material/schedule:",key=kk("defer"))
                    if simpler or act=='rephrase':
                        ss[shortkey]=not ss.get(shortkey,False)
                        st.rerun()
                    if skip or act=='later':
                        gd.defer(p,step,asked)
                        ss.pop(kk("open_point"),None)
                        st.rerun()
                    if raw:
                        e=gd.parse(p,step,raw,asked)
                        if e["flags"]:
                            st.warning(e["flags"][0]+" · Précisez votre réponse ou choisissez « Plus tard ».")
                        else:
                            gd.record(p,e,q,source)
                            ss.pop(kk("open_point"),None)
                            st.rerun()
                elif not later:
                    st.markdown('<div class="question">'+("Étape validée" if step in p["complete"] else "Vos réponses sont enregistrées.")+'</div>',unsafe_allow_html=True)
                    if step not in p['complete']:
                        if st.button("Valider cette étape",type="primary",icon=":material/check:"):
                            p["complete"].append(step)
                            jump_to(min(step+1,6))
                    elif step<6:
                        if st.button("Étape suivante",type="primary"):
                            jump_to(step+1)
                    elif len(p['complete'])<7:
                        j=next(i for i in range(7) if i not in p['complete'])
                        if st.button("Reprendre · "+steps[j],type="primary"):
                            jump_to(j)
                    elif not participant_mode and st.button("Télécharger les A3",type="primary"):
                        go_to(10)
                if later:
                    with st.expander(f"À reprendre ({len(later)})",expanded=not active):
                        for key in later:
                            if st.button(gd.question(p,step,key,True),key=kk("later_"+str(step)+key)):
                                gd.defer(p,step,key,False)
                                ss[kk("open_point")]=key
                                st.rerun()
                    if not active and step<6 and st.button("Continuer en brouillon",type="primary"):
                        jump_to(step+1)
            if not locked:
                with st.container(horizontal=True):
                    if st.button("Ishikawa",icon=":material/hub:"):
                        switch_tool("Ishikawa")
                    if st.button("5 Pourquoi",icon=":material/account_tree:"):
                        switch_tool("5 Pourquoi")
        if participant_mode:
            if st.button("Préparer le PDF C",icon=":material/picture_as_pdf:"):
                ss[kk("pdfonly")]=(digest(p),pdf(p,"C"))
            saved=ss.get(kk("pdfonly"))
            if saved and saved[0]==digest(p):
                st.download_button("Télécharger la fiche C",saved[1],"Nexus_C.pdf","application/pdf")
        elif not locked and step==6 and len(p["complete"])<7:
            st.caption(f"{len(p['complete'])} étapes validées sur 7. Les autres restent en brouillon.")


def cause_tool(tool,gd,switch_tool):
    from core.causes import WHY
    with st.container(key="chatbox"):
        if tool=="Ishikawa":
            p["m_count"]=st.radio("Diagramme d’Ishikawa",[6,5],index=0 if causes.size(p)==6 else 1,
                format_func=lambda n:f"{n}M",horizontal=True,key=kk("method_m"))
        fish,chain=map6(p,"C")
        choices=list(fish) if tool=="Ishikawa" else WHY
        cursor=kk("cursor"+tool)
        current=ss.get(cursor,choices[0])
        if current not in choices:
            current=choices[0]
        field=st.selectbox("Branche" if tool=="Ishikawa" else "Niveau",choices,
                           index=choices.index(current),key=kk("choose"+tool+current+str(len(choices))))
        if field!=current:
            ss[cursor]=field
            st.rerun()
        val=fish[field] if field in fish else chain[WHY.index(field)]
        effect=causes.effect(p,focus(common)).split(' · ',1)[-1]
        q=causes.question(field,effect,chain).split(" · ",1)[-1]
        st.markdown('<div class="question">'+escape(q)+'</div>',unsafe_allow_html=True)
        if not val.startswith("Piste ·"):
            st.text(val)
        else:
            with st.expander("Voir une piste à vérifier"):
                st.text(val.split(" · ",1)[-1])
        raw=st.chat_input("Votre hypothèse et le contrôle proposé…",key=kk("field"+field))
        with st.container(horizontal=True):
            nxt=choices.index(field)+1
            skip=st.button("Suivant" if nxt<len(choices) else "Terminer",icon=":material/arrow_forward:")
            if st.button("Vue d’ensemble",icon=":material/list:"):
                ss[kk("summary_"+tool)]=not ss.get(kk("summary_"+tool),False)
                st.rerun()
        if raw and gd.intent(raw)!="later":
            e=gd.parse(p,p["step"],raw,field=field)
            if e["flags"]:
                st.warning("Précisez la piste ou passez à la suivante.")
            else:
                gd.record(p,e,q)
                skip=True
        if skip:
            if nxt==len(choices):
                ss.pop(cursor,None)
                switch_tool("Dialogue")
                return
            ss[cursor]=choices[nxt]
            st.rerun()
        if ss.get(kk("summary_"+tool)):
            for item in choices:
                st.markdown("**"+item+"**")
                st.text(fish[item] if item in fish else chain[WHY.index(item)])


def editor(rows, fields, key, config=None, dynamic=True):
    df = pd.DataFrame(rows, columns=fields)
    for k in fields:
        df[k] = df[k].fillna("").astype(str)
    return (
        editable(
            df,
            num_rows="dynamic" if dynamic else "fixed",
            hide_index=True,
            width="stretch",
            column_config=config or {},
            key=kk(key + digest(rows)),
        )
        .fillna("")
        .to_dict("records")
    )


def investigation():
    blind()
    v = st.radio("Méthode", ["C"] if participant_mode else ["C", "B"], horizontal=True)
    st.caption("Faites valider chaque essai par le responsable habilité.")
    if locked:
        data(p["register"][v])
        data(p["actions"].get(v, []))
        return
    st.subheader("Registre des hypothèses")
    reg = editor(
        p["register"][v],
        FIELDS,
        "reg" + v,
        {
            "6M": st.column_config.SelectboxColumn(options=M),
            "Statut": st.column_config.SelectboxColumn(
                options=STATUS, default=STATUS[0]
            ),
        },
    )
    if st.button("Enregistrer les investigations"):
        p["register"][v] = validate(reg)
        st.rerun()
    st.subheader("Plan d’action")
    columns = [
        "Action",
        "Pilote",
        "Échéance",
        "Ressources",
        "Coût",
        "Risque",
        "Arrêt du pilote",
        "Indicateur",
        "Acceptation",
        "Résultat",
        "Preuve",
        "Statut",
    ]
    if v == "B" and v not in p["actions"]:
        p["actions"][v] = [
            {
                "Action": r["Action conditionnelle"],
                "Pilote": r["Pilote"],
                "Échéance": r["Échéance"],
                "Statut": "Conditionnelle",
            }
            for r in p["register"][v]
        ]
    plan = editor(p["actions"].get(v, []), columns, "act" + v)
    if st.button("Enregistrer le plan"):
        p["actions"][v] = plan
        st.rerun()
    if ss.get("advanced",False) and ss.get("show_risk",False):
        with st.expander("AMDEC • échelles de 1 à 10"):
            risk = editor(
                p.get("extra", {}).get("AMDEC " + v, []),
                ["Mode", "Gravité", "Occurrence", "Détection"],
                "risk" + v,
            )
            if st.button("Calculer les indices de priorité"):
                for row in risk:
                    vals = [number(row[k]) for k in ("Gravité", "Occurrence", "Détection")]
                    if not all(x != None and x == int(x) and 1 <= x <= 10 for x in vals):
                        raise ValueError("Saisir trois notes entières de 1 à 10.")
                    row["IPR"] = int(vals[0] * vals[1] * vals[2])
                p.setdefault("extra", {})["AMDEC " + v] = risk
                st.rerun()
            data(p.get("extra", {}).get("AMDEC " + v, []))
    edit_sheet(v)


def edit_sheet(v):
    if v=="B":
        with st.expander("Diagrammes B"):
            f, chain = map6(p, v)
            a, b = st.columns(2)
            fr = {
                k: a.text_area(k, val, key=kk("fish" + v + k + digest(val)))
                for k, val in f.items()
            }
            ch = [
                b.text_area(
                    f"Pourquoi {j + 1} • mécanisme et preuve",
                    val,
                    key=kk("why" + v + str(j) + digest(val)),
                )
                for j, val in enumerate(chain)
            ]
            if st.button("Enregistrer les diagrammes"):
                p["chain"][v] = [fr, ch]
                st.rerun()
    with st.expander("Modifier la fiche "+v):
        src = synthesis(p) if v == "C" else p["stats"]["sections"]
        revised = {}
        for k, t in src.items():
            val = p["overrides"].get(v, {}).get(k, t)
            z = st.text_area(k, val, key=kk("edit" + v + k + digest(val)))
            if z != t:
                revised[k] = z
        st.caption(
            "Les rubriques réécrites remplacent la synthèse automatique. Le journal original reste conservé."
        )
        if st.button("Enregistrer la fiche"):
            p["overrides"][v] = revised
            st.rerun()


def money():
    blind()
    st.caption(
        "Montants sur 12 mois. Le calcul suppose une dépense initiale et des économies uniformes. Renseigner 0 seulement pour un poste réellement nul."
    )
    if locked:
        st.json(p["money"])
        return
    cur = st.selectbox(
        "Devise",
        ["MAD", "EUR", "USD"],
        index=["MAD", "EUR", "USD"].index(p["currency"]),
        disabled=bool(p["money"]),
    )
    v = st.radio("Étude", ["C"] if participant_mode else ["B", "C"], horizontal=True)
    typ = st.radio("Nature", ["Estimation", "Mesure terrain"], horizontal=True)
    prev = p["money"].get(v, {}).get(typ, {})
    cols = st.columns(3)
    row = {}
    for j, k in enumerate(COST + ["Économies sur 12 mois"]):
        row[k] = cols[j % 3].number_input(
            k + " • " + cur,
            value=prev.get(k),
            min_value=0.0,
            key=kk(v + typ + k),
            placeholder="Non mesuré",
        )
    row["Pièce justificative"] = st.text_input(
        "Référence du devis, relevé ou facture",
        prev.get("Pièce justificative", ""),
        key=kk(v + typ + "src"),
    )
    vals = finance(row)
    metrics({k: round(x, 2) if x != None else None for k, x in vals.items()})
    if st.button("Enregistrer le bilan"):
        if typ == "Mesure terrain" and not row["Pièce justificative"].strip():
            raise ValueError("Une mesure doit être justifiée.")
        p["currency"] = cur
        p["money"].setdefault(v, {})[typ] = row | vals
        st.success("Bilan enregistré.")


def comparison():
    blind()
    if not locked:
        st.warning(
            "La clôture verrouille les trois fiches. Vous pouvez déjà les télécharger dans Exports A3."
        )
        backup()
        ok = st.checkbox("Je clôture les deux démarches et passe à la comparaison.")
        if st.button("Clôturer B et C", disabled=not ok, type="primary"):
            freeze(p)
            st.rerun()
        return
    st.caption(
        f"Revue B {len(p['review'])}/9 • Étapes C {len(p['complete'])}/7 • Temps de calcul seul {p['elapsed']:.3f} s"
    )
    with st.expander("Confronter les fiches"):
        k = st.selectbox("Rubrique A3", HEAD)
        for v, col in zip("ABC", st.columns(3)):
            col.subheader(v)
            col.text(sheet(p, v)[k] or NA)
    st.subheader("Données observées • " + p["currency"])
    meas = {}
    for v, col in zip("ABC", st.columns(3)):
        with col:
            rec = p["measure"].get(v, {})
            st.write("**Méthode " + v + "**")
            tested = st.checkbox(
                "Testée sur le terrain",
                value=rec.get("Terrain", False),
                key=kk("terrain" + v),
            )
            meas[v] = {"Terrain": tested}
            for h in METRICS:
                meas[v][h] = (
                    st.number_input(
                        h,
                        value=rec.get(h),
                        key=kk("val" + v + h),
                        placeholder="Non mesuré",
                        min_value=0.0 if h not in METRICS[-2:] else None,
                    )
                    if tested or h in METRICS[:2]
                    else None
                )
            if not tested:
                st.caption("Efficacité industrielle non mesurée.")
            meas[v]["Source"] = st.text_input(
                "Justificatif", rec.get("Source", ""), key=kk("pr" + v)
            )
    st.subheader("Grille pondérée")
    st.caption(
        "0 absent ou erroné · 1 très faible · 2 partiel · 3 acceptable · 4 solide · 5 démontré. Définir les seuils dans Ancrage. Les lignes incomplètes sont exclues pour les trois méthodes. Poids nul pour désactiver un critère."
    )
    grid = p["grid"] or default_grid()
    df = pd.DataFrame(grid)
    for v in "ABC":
        df[v] = pd.to_numeric(df[v], errors="coerce").astype(float)
    df = editable(
        df,
        hide_index=True,
        num_rows="dynamic",
        width="stretch",
        height=410,
        key=kk("grid" + digest(grid)),
        column_config={
            **{
                v: st.column_config.NumberColumn(min_value=0.0, max_value=5.0, step=1.0)
                for v in "ABC"
            },
            "Poids": st.column_config.NumberColumn(min_value=0.0),
        },
    )
    rows = df.astype(object).where(pd.notna(df), None).to_dict("records")
    conclusion = st.text_area("Conclusion de l’évaluateur", p["conclusion"])
    ok = st.checkbox("Je valide les notes et les pièces justificatives.")
    if st.button("Enregistrer l’évaluation", type="primary"):
        if any(x["Terrain"] and not x["Source"].strip() for x in meas.values()):
            raise ValueError("Justifier les mesures terrain.")
        scores = compare(rows, ok, meas)
        p.update(
            measure=meas, grid=rows, scores=scores, approved=ok, conclusion=conclusion
        )
        st.rerun()
    if p["scores"]:
        st.caption("Dernière évaluation validée • scores / 100")
        data([{"Méthode": k, **x} for k, x in p["scores"].items()])
        use = [
            r for r in p["grid"] if r.get("Poids") and all(r[k] != None for k in "ABC")
        ]
        chart = go.Figure()
        for k in "ABC":
            chart.add_trace(
                go.Scatterpolar(
                    r=[r[k] for r in use + use[:1]],
                    theta=[r["Critère"] for r in use + use[:1]],
                    name=k,
                    fill="toself",
                )
            )
        if len(use) >= 3:
            graph(chart.update_layout(polar=dict(radialaxis=dict(range=[0, 5]))))
        graph(
            px.bar(
                pd.DataFrame(
                    [
                        {"Méthode": k, "Score": x["score"]}
                        for k, x in p["scores"].items()
                    ]
                ),
                x="Méthode",
                y="Score",
                range_y=[0, 100],
                color="Méthode",
            )
        )
    else:
        notice("Aucun score validé sur des critères communs.")
    m = common["meta"]
    if m["initial"] != None and m["cible"] != None:
        with st.expander("Simulation hypothétique • sans valeur prédictive"):
            for v in "ABC":
                t = st.slider(
                    "Part de l’écart comblée (%) • " + v,
                    0,
                    120,
                    p.get("simulation", {}).get(v, {}).get("part", 0),
                )
                x = m["initial"] + (m["cible"] - m["initial"]) * t / 100
                p.setdefault("simulation", {})[v] = {"part": t, "projection": x}
                st.write(f"{x:.4g} {m['unite']}")


def export():
    from core import delivery
    from core.guided import TITLES
    names={"A":"Humain","B":"IA classique","C":"IA coach"}
    versions=delivery.available(p)
    if versions=="A":
        st.caption("Pour générer B et C, validez votre dossier puis lancez l’étude.")
        if st.button("Ouvrir le cadrage",type="primary"):
            go_to(3)
    if participant_mode:
        st.caption("Session C isolée · le projet principal contient la référence humaine et la fiche B.")
        if st.button("Reprendre le projet principal"):
            go_to(11)
    revision=digest(p)
    if ss.get("documents_key")!=revision or not ss.get("pdfs"):
        with st.spinner("Mise en page des fiches A3…"):
            docs=delivery.generate_pdfs(p)
            bundle=delivery.package(p,docs)[2] if versions=="ABC" else None
            ss.update(documents_key=revision,pdfs=docs,three=bundle)
    docs=ss["pdfs"]
    if versions=="ABC":
        st.download_button("Télécharger les 3 A3",ss.three,"A3_Humain_IA_Coach.zip","application/zip",icon=":material/folder_zip:",type="primary",on_click="ignore")
    colors={"A":"#2458c4","B":"#008274","C":"#bd522a"}
    for v,col in zip(versions,st.columns(len(versions))):
        with col.container(border=True):
            st.markdown(f'<div class="filelabel" style="color:{colors[v]}">A3 {v}</div><div class="filetitle">{names[v]}</div>',unsafe_allow_html=True)
            if v=="A":
                filled=sum(bool(x.strip()) for x in list(sheet(p,"A").values())[:9])
                status=f"{filled}/9 rubriques renseignées"
            elif v=="B":
                status=f"{len(p['review'])}/9 rubriques relues"
            else:
                status=f"{len(p['complete'])}/7 étapes validées"
            st.caption(status)
            st.download_button("PDF "+v,docs[v],delivery.NAMES[v],"application/pdf",icon=":material/download:",width="stretch",on_click="ignore")
            if not locked and st.button("Ouvrir la fiche "+v,key="view52"+v,width="stretch"):
                go_to({"A":4,"B":5,"C":6}[v])
    if versions=="ABC":
        unfilled=[k for k in HEAD if not sheet(p,"A").get(k,"").strip()]
        if unfilled or len(p['complete'])<7 or len(p['review'])<9 or causes.rate_notice(p):
            with st.expander("Points à vérifier avant diffusion"):
                if unfilled:
                    st.write("A · "+" · ".join(unfilled))
                if len(p["review"])<9:
                    st.write("B · "+" · ".join(k for k in HEAD if k not in p["review"]))
                if len(p["complete"])<7:
                    st.write("C · "+" · ".join(t for i,t in enumerate(TITLES) if i not in p["complete"]))
                if causes.rate_notice(p):
                    st.caption(causes.rate_notice(p))
        if locked:
            st.download_button("Comparaison des méthodes",pdf(p,"ABC"),"Comparaison.pdf","application/pdf",icon=":material/compare_arrows:",on_click="ignore")
    with st.expander("Autres formats et sauvegarde"):
        backup()
        if "C" in versions:
            st.download_button("Journal C",dump(p["log"]),"Dialogue.json")
        with st.container(horizontal=True):
            for v in versions:
                content=sheet(p,v)
                if v in ("B","C"):
                    f,why=map6(p,v)
                    content.update(f)
                    content.update(dict(zip(causes.WHY,why)))
                st.download_button("Texte "+v,"\n\n".join("## "+k+"\n"+t for k,t in content.items()),v+".md")
        if versions=="ABC":
            st.caption("Le dossier complet comprend aussi les données sources en clair.")
            if st.button("Préparer le dossier complet",type="primary"):
                ss.outputs=(revision,*delivery.package(p,docs,full=True))
            if ss.get("outputs") and ss.outputs[0]==revision:
                for i,f in enumerate(["NEXUS.xlsx","CSV.zip","Dossier_A3.zip"],1):
                    st.download_button(f,ss.outputs[i],f,on_click="ignore")


def history():
    st.caption(
        "Les sauvegardes incluent données et images en clair. Stocker uniquement sur un poste autorisé. La clé API reste hors du projet."
    )
    folder = root / "archives"
    if p:
        backup()
        if local_storage and st.button("Archiver une version sur ce poste"):
            folder.mkdir(exist_ok=True)
            path = folder / (
                datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
                + "-"
                + uuid.uuid4().hex[:5]
                + ".json"
            )
            path.write_bytes(save(p))
            st.success("Version enregistrée dans archives.")
        with st.expander("Journal du projet"):
            st.json(p["trace"])
    f = st.file_uploader("Restaurer une sauvegarde NEXUS 4 ou 5", type="json")
    if f and st.button("Restaurer le JSON"):
        activate(restore(f.getvalue()), 3)
    with st.expander("Reprendre une fiche C depuis son PDF"):
        st.caption("Ce mode ouvre C seul. Pour réunir A, B et C, utilisez Dossier industriel → Reprendre mes réponses depuis un PDF C.")
        old = st.file_uploader("PDF C avec journal", type="pdf")
        if old and st.button("Reprendre le dialogue"):
            activate(recover_c(old.getvalue()),6)
    paths = sorted(folder.glob("*.json"), reverse=True) if local_storage else []
    if paths:
        choice = st.selectbox("Versions locales", paths, format_func=lambda f: f.stem)
        if st.button("Reprendre la version"):
            activate(restore(choice.read_bytes()), 3)


def settings():
    ss.show_risk=st.toggle("Activer l’AMDEC dans Investigation",value=ss.get("show_risk",False))
    records = list(profile_path.glob("*.json")) if local_storage else []
    if records:
        st.caption(
            f"{len(records)} correspondances locales. Seules les empreintes des colonnes et unités sont conservées."
        )
        if st.button("Effacer les correspondances locales"):
            for f in records:
                f.unlink()
            st.rerun()
    st.caption(
        "Le mode local repose sur des règles. Avec un modèle génératif, chaque nouvelle question nécessite une autorisation dans le dialogue."
    )
    for k, opts in [
        ("provider", ["Règles locales", "Ollama", "OpenAI"]),
        ("level", ["Débutant", "Intermédiaire", "Expert"]),
    ]:
        ss[k] = st.selectbox(
            "Moteur" if k == "provider" else "Niveau",
            opts,
            opts.index(ss.get(k, opts[0] if k == "provider" else opts[1])),
        )
    if ss.provider != "Règles locales":
        ss.model = st.text_input(
            "Modèle installé ou identifiant API",
            ss.get(
                "model",
                os.getenv("OPENAI_MODEL", "") if ss.provider == "OpenAI" else "",
            ),
        )
        if ss.provider == "OpenAI":
            ss.token = st.text_input(
                "Clé de session",
                value=ss.get("token", os.getenv("OPENAI_API_KEY", "")),
                type="password",
            )
        st.warning(
            "OpenAI est un service externe potentiellement payant. Utiliser seulement des données dont la transmission est autorisée. Ollama utilise le port local 11434."
        )
    if st.button("Effacer la clé de session"):
        ss.token = ""
        st.rerun()


def home():
    st.markdown(
        """<div class="banner"><svg style="float:right;width:40%;max-width:440px;margin-left:12px" viewBox="0 0 420 235" role="img" aria-label="Le cadrage commun alimente les trois méthodes A, B et C, puis la comparaison."><g fill="none" stroke="#d9bc80" stroke-width="1.5"><path d="M88 118H127V44H190M127 118H190M127 118V192H190M252 44H292V118H333M252 118H333M252 192H292V118"/><rect x="7" y="89" width="81" height="57" rx="9"/><rect x="190" y="21" width="62" height="46" rx="8"/><rect x="190" y="95" width="62" height="46" rx="8"/><rect x="190" y="169" width="62" height="46" rx="8"/><rect x="333" y="89" width="80" height="57" rx="9"/></g><g fill="#f7efdc" font-family="Arial,sans-serif" text-anchor="middle" font-size="11"><text x="47" y="115">Cadrage</text><text x="47" y="130">commun</text><text x="221" y="41" font-size="18">A</text><text x="221" y="55">Humain</text><text x="221" y="115" font-size="18">B</text><text x="221" y="129">IA</text><text x="221" y="189" font-size="18">C</text><text x="221" y="203">Coach</text><text x="373" y="112">Comparer</text><text x="373" y="127">les A3</text></g><circle cx="127" cy="118" r="4" fill="#8bd5bd"/><circle cx="292" cy="118" r="4" fill="#8bd5bd"/></svg><small>LEAN 5.0 · EXCELLENCE OPÉRATIONNELLE</small><h1>A3 NEXUS <span>Flow.</span></h1><p>Un même problème industriel, trois méthodes d'investigation. Confrontez les hypothèses aux preuves terrain et comparez les décisions.</p></div>""",
        unsafe_allow_html=True,
    )
    for col, (letter, title, desc, color) in zip(
        st.columns(3),
        [
            (
                "A",
                "Expert humain",
                "Retrouver les observations et décisions historiques.",
                "#254c77",
            ),
            (
                "B",
                "IA classique",
                "Analyser les mesures et préparer les essais.",
                "#16776a",
            ),
            (
                "C",
                "IA coach",
                "Questionner le phénomène et construire sa fiche.",
                "#92703b",
            ),
        ],
    ):
        col.markdown(
            f'<div class="card" style="--tone:{color}"><b>MÉTHODE {letter}</b><h3>{title}</h3><p>{desc}</p></div>',
            unsafe_allow_html=True,
        )
    st.write("")
    if st.button(
        "Importer une fiche A3", type="primary", icon=":material/upload_file:"
    ):
        go_to(1)
    demos()


def human():
    base=p["history"]
    sections=sheet(p,"A")
    st.caption("Fiche de référence · "+p["doc"]["name"])
    if locked:
        show_sections(sections)
    else:
        k=st.selectbox("Rubrique",list(HEAD)+["À classer"],key=kk("a_section"))
        with st.form(kk("human_"+k)):
            value=st.text_area("Texte de la fiche humaine",sections.get(k,""),height=270,
                key=kk("human_text"+k+digest(sections.get(k,""))),placeholder="Saisissez uniquement les éléments de la fiche humaine.")
            if st.form_submit_button("Enregistrer la rubrique",type="primary"):
                if value.strip() and value.strip()!=base.get(k,"").strip():
                    p["overrides"].setdefault("A",{})[k]=value.strip()
                else:
                    p["overrides"].get("A",{}).pop(k,None)
                st.rerun()
        if k in p["overrides"].get("A",{}):
            with st.expander("Voir la transcription initiale"):
                st.text(base.get(k,"") or "Aucun texte classé ici.")
                if st.button("Rétablir le texte d’origine"):
                    p["overrides"]["A"].pop(k,None)
                    st.rerun()
    if st.button("Ouvrir les exports"):
        go_to(10)
    if not st.toggle("Afficher les visuels importés"):
        return
    for g in p["doc"]["sheets"]:
        if g["kind"] == "cache graphique":
            with st.expander(g["name"]):
                values = g["cells"]
                a = [
                    (v["v"], number(values.get("B" + k[1:], {}).get("v")))
                    for k, v in values.items()
                    if k.startswith("A") and k != "A1"
                ]
                if a:
                    graph(
                        px.bar(
                            pd.DataFrame(a, columns=["Catégorie", "Valeur"]),
                            x="Catégorie",
                            y="Valeur",
                        )
                    )
    for im in p["doc"]["images"]:
        if "example" not in norm(im["source"]):
            st.image(base64.b64decode(im["png"]), caption=im["source"])


with st.sidebar:
    st.markdown(' <div class="nexus-brand"><strong>A3 NEXUS</strong><small>Lean 5.0 · Intelligence &amp; terrain</small></div>', unsafe_allow_html=True)
    def flip_advanced():
        ss.advanced=ss.adv_switch
        if not ss.advanced and ss.get("menu") in (NAV[2],NAV[7],NAV[8],NAV[12]):
            ss.menu=NAV[6] if common else NAV[0]
    extra=ss.get("advanced",False)
    base_nav=[0,1,3,4,5,6,9,10,11] if p else [0,1,11]
    if participant_mode:
        base_nav=[3,6,10,11]
    if extra:
        base_nav=sorted(set(base_nav+([7,8,12] if participant_mode else [2,7,8,12] if p else [12])))
    if ss.get("menu") in NAV:
        i=NAV.index(ss.menu)
        if i not in base_nav:
            base_nav=sorted(base_nav+[i])
    page=st.radio("Navigation",[NAV[i] for i in base_nav],key="menu",label_visibility="collapsed")
    st.divider()
    st.toggle("Outils avancés",key="adv_switch",on_change=flip_advanced)
    if p:
        if NAV.index(page) not in (9, 10, 11):
            backup()
index = NAV.index(page)
if index and index!=6:
    st.title(page)
try:
    if participant_mode and index not in (3, 6, 7, 8, 10, 11, 12):
        notice("Poste C isolé. Aucune fiche A ou B ne figure dans cette session.")
        backup()
        if st.button("Accéder au coach"):
            go_to(6)
    elif not p and index not in (0, 1, 11, 12):
        notice("Ouvrez un document ou un exemple pour commencer.")
        demos()
    else:
        [
            home,
            upload,
            diagnostic,
            dossier,
            human,
            classical,
            coach,
            investigation,
            money,
            comparison,
            export,
            history,
            settings,
        ][index]()
except Exception as exc:
    st.error("Opération interrompue • " + str(exc))
    st.caption(
        "Votre dossier reste accessible dans Historique."
    )
