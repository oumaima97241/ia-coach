"""Import en mémoire. Aucun moteur VBA, lien externe ou évaluation de formule."""

import csv, io, zipfile, re, json, base64, shutil, subprocess, os, posixpath, math, hashlib
from pathlib import Path
from datetime import date, datetime, time
from lxml import etree as ET
from openpyxl.utils import get_column_letter as col, coordinate_to_tuple
from openpyxl.styles.numbers import BUILTIN_FORMATS, is_date_format
from openpyxl.utils.datetime import from_excel, MAC_EPOCH, WINDOWS_EPOCH
from PIL import Image, ImageOps
from . import formats as filetypes
from io import BytesIO

MAX = 300000


def addr(r, c):
    return f"{col(c)}{r}"


def xml(z, path):
    return ET.fromstring(
        z.read(path),
        parser=ET.XMLParser(resolve_entities=False, no_network=True, load_dtd=False),
    )


def rels(z, p):
    d, f = posixpath.split(p)
    n = posixpath.join(d, "_rels", f + ".rels")
    if n not in z.namelist():
        return {}
    return {
        e.get("Id"): posixpath.normpath(posixpath.join(d, e.get("Target", ""))).lstrip(
            "/"
        )
        for e in xml(z, n)
        if e.get("TargetMode") != "External"
    }


def safezip(b):
    z = zipfile.ZipFile(BytesIO(b))
    if (
        len(z.infolist()) > 6000
        or sum(x.file_size for x in z.infolist()) > 160_000_000
        or any(x.flag_bits & 1 for x in z.infolist())
    ):
        raise ValueError("Archive trop volumineuse ou chiffrée.")
    return z


def decode(b):
    for enc in (["utf-16"] if b[:2] in (b"\xff\xfe", b"\xfe\xff") else []) + [
        "utf-8-sig",
        "cp1252",
        "latin1",
    ]:
        try:
            return b.decode(enc)
        except UnicodeError:
            pass


def textnodes(e):
    return "".join(t.text or "" for t in e.iter("{*}t"))


def ocr(b, lang):
    exe = shutil.which("tesseract") or os.path.join(
        os.environ.get("ProgramFiles", ""), "Tesseract-OCR", "tesseract.exe"
    )
    if not os.path.isfile(exe):
        raise ValueError("Tesseract absent.")
    if not re.fullmatch(r"(?:eng|fra|ara)(?:\+(?:eng|fra|ara))*", lang):
        raise ValueError("Langue OCR incorrecte")
    res = subprocess.run(
        [exe, "stdin", "stdout", "-l", lang], input=b, capture_output=True, timeout=35
    )
    if res.returncode:
        raise ValueError("OCR indisponible, vérifier les langues installées.")
    return res.stdout.decode("utf8", "replace")


def read(name, b, lang=None, member=None, visual=True):
    if not b or len(b) > 40 * 1024**2:
        raise ValueError("Document vide ou supérieur à 40 Mo.")
    ext = filetypes.extension(name,b)
    if ext == ".zip":
        z = safezip(b)
        if not member or member.lower().endswith(".zip"):
            raise ValueError("Sélectionnez un document non imbriqué.")
        return read(member, z.read(member), lang, visual=visual)
    doc = dict(
        name=Path(name).name,
        sha=hashlib.sha256(b).hexdigest(),
        sheets=[],
        issues=[],
        images=[],
        charts=[],
        warnings=[],
    )
    count = 0

    def new(n, state="visible", kind="cellules"):
        sh = dict(name=n, state=state, kind=kind, cells={}, merges=[], objects=[])
        doc["sheets"].append(sh)
        return sh

    def put(s, ref, v, fmt="", formula=None, error=None, style=""):
        nonlocal count
        if v in ("", None) and not formula and not error:
            return
        count += 1
        if count > MAX:
            raise ValueError("Au-delà de 300 000 cellules, scinder le document.")
        if isinstance(v, (date, time, datetime)):
            v = v.isoformat()
        if isinstance(v, float) and not math.isfinite(v):
            v = None
            error = "Nombre non fini"
        pct = bool(re.search("%", re.sub(r'"[^"]*"|\\.', "", fmt)))
        if error or (formula and v is None):
            doc["issues"].append(
                dict(
                    feuille=s["name"],
                    cellule=ref,
                    motif=error or "Formule sans cache",
                    formule=formula,
                )
            )
            v = None
        cell = {"v": v}
        if pct and type(v) in (float, int):
            cell["v"] = round(v * 100, 12)
            cell["pct"] = True
            cell["raw"] = v
        if formula:
            cell["formula"] = formula
        if error:
            cell["error"] = error
        if fmt:
            cell["format"] = fmt
        if style:
            cell["style"] = style
        s["cells"][ref] = cell

    def grid(n, rows, kind="cellules", offset=(0, 0), state="visible"):
        s = new(n, state, kind)
        for i, row in enumerate(rows, offset[0] + 1):
            for j, v in enumerate(row, offset[1] + 1):
                if v is not None and v != "":
                    put(s, addr(i, j), v)
        return s

    def lines(n, t, kind="texte"):
        grid(n, ([x] for x in t.splitlines()), kind)

    def pic(n, raw, force=False):
        try:
            if len(doc["images"]) >= 30:
                raise ValueError("limite de 30 images")
            from .vision import emf, scan

            if n.lower().endswith(".svg"):
                tree = ET.fromstring(
                    raw, parser=ET.XMLParser(resolve_entities=False, no_network=True)
                )
                words = ["".join(e.itertext()) for e in tree.iter("{*}text")]
                if words:
                    lines(n, "\n".join(words), "forme")
                else:
                    doc["warnings"].append(n + " • vectoriel non rendu")
                return
            if n.lower().endswith(".emf"):
                t = emf(raw)
                if t:
                    lines(n, t, "EMF")
                else:
                    doc["warnings"].append(n + " sans texte récupérable")
                return
            im = Image.open(BytesIO(raw))
            if im.width * im.height > 24000000:
                raise ValueError("image trop grande")
            im = ImageOps.exif_transpose(im).convert("RGBA")
            bg = Image.new("RGB",im.size,"white")
            bg.paste(im,mask=im.getchannel("A"))
            im=bg
            im.thumbnail((1900, 1900))
            buf = BytesIO()
            im.convert("RGBA").convert("RGB").save(buf, "PNG")
            if sum(len(i["png"]) for i in doc["images"]) > 22000000:
                raise ValueError("budget image dépassé")
            doc["images"].append(
                dict(source=n, png=base64.b64encode(buf.getvalue()).decode())
            )
            if visual and (force or "example" not in n.lower()) and len(doc["images"]) <= 10:
                tokens, rows = [], []
                if lang in (None,"auto"):
                    try:
                        tokens, rows = scan(im, force or lang == "auto")
                    except Exception:
                        if "Détection RapidOCR indisponible." not in doc["warnings"]:
                            doc["warnings"].append("Détection RapidOCR indisponible.")
                    if not tokens and (force or lang=="auto"):
                        for language in ("fra+eng","eng"):
                            try:
                                t=ocr(buf.getvalue(),language)
                                if t.strip(): lines("OCR "+n,t,"OCR")
                                break
                            except Exception:
                                if language=="eng": doc["warnings"].append(n+" • OCR indisponible. Installer les langues Tesseract ou RapidOCR.")
                if tokens:
                    doc["images"][-1]["tokens"] = tokens
                if rows:
                    grid("OCR · " + n, rows, "Pareto OCR")
                if tokens:
                    lines("Texte · " + n, "\n".join(r[2] for r in tokens), "OCR")
            if lang and lang != "auto" and len(doc["images"]) <= 10:
                lines("OCR " + n, ocr(buf.getvalue(), lang), "OCR")
        except Exception as e:
            doc["warnings"].append(n + " • " + str(e))

    def chart(p, origin):
        x = xml(z, p)
        if "chartEx" in p:
            names = {e.get("name"): e.text for e in wb.iter("{*}definedName")}
            for k, series in enumerate(x.iter("{*}data"), 1):
                refs = [names.get(e.text, e.text) for e in series.iter("{*}f")]
                doc["charts"].append(
                    {
                        "source": origin,
                        "xml": p,
                        "série": k,
                        "titre": textnodes(x),
                        "plages": refs,
                        "points": None,
                        "mode": "ChartEx • consulter les cellules liées",
                    }
                )
            return
        for k, ser in enumerate(x.iter("{*}ser"), 1):
            desc = {
                "source": origin,
                "xml": p,
                "série": k,
                "titre": "".join(
                    ser.xpath('./*[local-name()="tx"]//*[local-name()="v"]/text()')
                ),
                "plages": [f.text for f in ser.iter("{*}f")],
            }
            data = []
            for tags in [("cat", "xVal"), ("val", "yVal")]:
                node = next((e for e in ser if ET.QName(e).localname in tags), None)
                pts = {}
                if node is not None:
                    for pt in node.iter("{*}pt"):
                        v = pt.findtext("{*}v")
                        if v is not None:
                            pts[int(pt.get("idx"))] = v
                if node is not None and "%" in (
                    node.findtext(".//{*}formatCode") or ""
                ):
                    pts = {i: f"{float(v) * 100:.10g}%" for i, v in pts.items()}
                data.append(pts)
            desc["points"] = len(data[1])
            doc["charts"].append(desc)
            if data[1]:
                cache = grid(
                    f"{origin} · série {len(doc['charts'])}",
                    [["Libellé", desc["titre"] or "Valeur"]]
                    + [
                        [data[0].get(i, str(i + 1)), v]
                        for i, v in sorted(data[1].items())
                    ],
                    "cache graphique",
                )
                from .semantics import forbidden

                cache["historical"] = any(forbidden(a) for a in desc["plages"])
            else:
                doc["warnings"].append(
                    p + " sans cache numérique. Consulter les plages liées."
                )

    if ext in (".xlsx", ".xlsm", ".docx", ".pptx", ".ods", ".odt", ".odp", ".xlsb"):
        z = safezip(b)
    if ext in (".xlsx", ".xlsm"):
        wb = xml(z, "xl/workbook.xml")
        links = rels(z, "xl/workbook.xml")
        epoch = (
            MAC_EPOCH
            if any(p.get("date1904") in ("1", "true") for p in wb.iter("{*}workbookPr"))
            else WINDOWS_EPOCH
        )
        shared = (
            [textnodes(si) for si in xml(z, "xl/sharedStrings.xml")]
            if "xl/sharedStrings.xml" in z.namelist()
            else []
        )
        styles = []
        if "xl/styles.xml" in z.namelist():
            x = xml(z, "xl/styles.xml")
            formats = BUILTIN_FORMATS | {
                int(e.get("numFmtId")): e.get("formatCode", "")
                for e in x.iter("{*}numFmt")
            }
            styles = [
                formats.get(int(e.get("numFmtId", "0")), "")
                for e in x.findall("{*}cellXfs/{*}xf")
            ]
        seen = set()
        for el in wb.iter("{*}sheet"):
            n = el.get("name")
            s = new(n, el.get("state", "visible"))
            try:
                path = links[next(v for a, v in el.attrib.items() if a.endswith("}id"))]
                x = xml(z, path)
                if "chartsheets/" in path:
                    s["kind"] = "graphique"
                s["merges"] = [m.get("ref") for m in x.iter("{*}mergeCell")]
                for c in x.iter("{*}c"):
                    ref = c.get("r")
                    t = c.get("t", "n")
                    i = int(c.get("s", 0))
                    fmt = styles[i] if i < len(styles) else ""
                    val = c.findtext("{*}v") or None
                    f = c.find("{*}f")
                    form = None if f is None else "=" + (f.text or "formule partagée")
                    try:
                        coordinate_to_tuple(ref)
                        if t == "inlineStr":
                            val = textnodes(c)
                        elif val is not None:
                            if t == "s":
                                val = shared[int(val)]
                            elif t == "n":
                                val = float(val)
                                if is_date_format(fmt):
                                    val = from_excel(val, epoch)
                            elif t == "b":
                                val = val == "1"
                    except Exception as e:
                        doc["warnings"].append(f"{n}!{ref} • {e}")
                        continue
                    put(s, ref, val, fmt, form, str(val) if t == "e" else None)
                for a in rels(z, path).values():
                    if a not in z.namelist():
                        continue
                    if "/tables/" in a or "/pivotTables/" in a:
                        ob = xml(z, a)
                        loc = ob.find("{*}location")
                        s["objects"].append(
                            dict(
                                type="TCD" if loc is not None else "table",
                                name=ob.get("name"),
                                ref=loc.get("ref")
                                if loc is not None
                                else ob.get("ref"),
                            )
                        )
                    if "/drawings/" in a and a.endswith(".xml"):
                        for j, sp in enumerate(xml(z, a).iter("{*}sp"), 1):
                            tx = textnodes(sp)
                            if tx:
                                lines(f"{n} · {a} forme {j}", tx, "forme")
                        for source in rels(z, a).values():
                            if source in seen or source not in z.namelist():
                                continue
                            seen.add(source)
                            if "/charts/chart" in source:
                                chart(source, n)
                            if "/media/" in source:
                                pic(n + " · " + source, z.read(source))
            except Exception as e:
                if count > MAX:
                    raise
                doc["warnings"].append(f"Lecture partielle de {n} • {e}")
        for p in z.namelist():
            if p in seen:
                continue
            if re.fullmatch(r"xl/charts/chart(?:Ex)?\d+.xml", p):
                try:
                    chart(p, "Graphique")
                except Exception as e:
                    doc["warnings"].append(str(e))
            if p.startswith("xl/media/"):
                pic(p, z.read(p))
    elif ext == ".xls":
        import xlrd

        book = xlrd.open_workbook(file_contents=b, formatting_info=True, on_demand=True)
        for sh in book.sheets():
            s = new(sh.name, "hidden" if sh.visibility else "visible")
            s["merges"] = [
                addr(r, c) + ":" + addr(u, v)
                for a, u, b0, v in sh.merged_cells
                for r, c in [(a + 1, b0 + 1)]
            ]
            for i in range(sh.nrows):
                for j, c in enumerate(sh.row(i)):
                    if c.ctype in (0, 6):
                        continue
                    fmt = book.format_map[
                        book.xf_list[c.xf_index].format_key
                    ].format_str
                    put(
                        s,
                        addr(i + 1, j + 1),
                        xlrd.xldate_as_datetime(c.value, book.datemode)
                        if c.ctype == 3
                        else c.value,
                        fmt,
                        error=xlrd.error_text_from_code.get(c.value, "Erreur")
                        if c.ctype == 5
                        else None,
                    )
    elif ext in (".ods",".odt",".odp",".fods",".fodt",".fodp",".xml"):
        packed=ext in (".ods",".odt",".odp")
        filetypes.xml_data(z.read("content.xml") if packed else b,new,put,lines,grid,ext!=".xml")
        if packed:
            for file in z.namelist():
                if file.startswith("Pictures/") and not file.endswith("/"): pic(file,z.read(file),True)
    elif ext == ".xlsb":
        from python_calamine import CalamineWorkbook

        book = CalamineWorkbook.from_filelike(BytesIO(b))
        for i, n in enumerate(book.sheet_names):
            sh = book.get_sheet_by_index(i)
            if sh.width * sh.height > 2000000:
                raise ValueError("Plage trop étendue.")
            grid(
                n,
                sh.to_python(skip_empty_area=True),
                offset=sh.start or (0, 0),
                state=str(book.sheets_metadata[i].visible),
            )
        doc["warnings"].append(
            "Valeurs Calamine. Vérifier les dates, fractions, formats et erreurs non exposés."
        )
    elif ext in (".csv", ".tsv", ".txt", ".md"):
        t = decode(b)
        if "\x00" in t: raise ValueError("Contenu binaire. Choisir un fichier texte UTF-8 ou UTF-16.")
        title = re.match(r"(?i)^sep=(.)\r?\n",t)
        if title: t=t[title.end():]
        try:
            delim = csv.Sniffer().sniff(t[:6000], delimiters="\t;|,").delimiter
        except csv.Error:
            delim = max("\t;|,", key=t.count)
        if title: delim=title[1]
        decimal_prose = (not title and delim == "," and len(t.splitlines()) == 1
                         and bool(re.search(r"[A-Za-zÀ-ÿ]{3,}\s+[A-Za-zÀ-ÿ]{3,}", t))
                         and "," not in re.sub(r"(?<=\d),(?=\d)", "", t))
        if ext in (".txt", ".md") and (decimal_prose or t.count(delim)<2 or (delim=="," and not any(line.count(",")>=2 for line in t.splitlines()))):
            lines("Texte", t)
        else:
            grid(
                Path(name).stem,
                csv.reader(io.StringIO(t), delimiter="\t" if ext == ".tsv" else delim),
            )
    elif ext in (".json", ".jsonl", ".ndjson"):
        t = decode(b)
        obj = (
            json.loads(t)
            if ext == ".json"
            else [json.loads(x) for x in t.splitlines() if x.strip()]
        )
        filetypes.records(obj,grid)
    elif ext in (".doc",".ppt",".pps"):
        lines("Document",filetypes.old_document(b,ext))
        doc["warnings"].append("Texte brut uniquement. Pour les tableaux et visuels, privilégier DOCX ou PPTX.")
    elif ext == ".rtf":
        lines("Document",filetypes.rtf_text(b))
        doc["warnings"].append("RTF simple. Contrôler le texte et les caractères spéciaux.")
    elif ext == ".docx":
        from docx import Document

        d = Document(BytesIO(b))
        lines("Document", "\n".join(p.text for p in d.paragraphs))
        for i, tab in enumerate(d.tables, 1):
            grid(f"Tableau {i}", [[c.text for c in r.cells] for r in tab.rows])
        for f in z.namelist():
            if f.startswith("word/media/") and not f.endswith("/"): pic(f,z.read(f),True)
            elif re.match(r'word/(header|footer)\d+\.xml$',f): lines(f,textnodes(xml(z,f)))
        for n,box in enumerate(xml(z,"word/document.xml").iter("{*}txbxContent"),1):
            lines(f"Zone de texte {n}",textnodes(box),"forme")
    elif ext == ".pptx":
        from pptx import Presentation

        for i, slide in enumerate(Presentation(BytesIO(b)).slides, 1):
            lines(
                f"Diapositive {i}",
                "\n".join(sh.text for sh in slide.shapes if sh.has_text_frame),
            )
            for j, sh in enumerate(slide.shapes, 1):
                if sh.has_table:
                    grid(
                        f"Diapo {i} tableau {j}",
                        [[c.text for c in r.cells] for r in sh.table.rows],
                    )
        for f in z.namelist():
            if f.startswith("ppt/media/") and not f.endswith("/"): pic(f,z.read(f),True)
    elif ext in (".htm", ".html"):
        from lxml.html import fromstring

        h = fromstring(decode(b))
        for tag in h.xpath("//style|//script"): tag.drop_tree()
        lines("Document", h.text_content())
        for i, tab in enumerate(h.xpath("//table")):
            grid(
                f"Table {i}",
                [
                    [c.text_content() for c in row.xpath("./th|./td")]
                    for row in tab.xpath(".//tr")
                ],
            )
    elif ext == ".pdf":
        import pdfplumber

        with pdfplumber.open(BytesIO(b)) as pdf:
            if len(pdf.pages)>100: doc["warnings"].append("Lecture limitée aux 100 premières pages.")
            scans=0
            for i, page in enumerate(pdf.pages[:100], 1):
                try:
                    t=page.extract_text() or ""
                    lines(f"Page {i}",t)
                    for j, tab in enumerate(page.extract_tables(),1):
                        grid(f"Page {i} tableau {j}",tab)
                except Exception:
                    doc["warnings"].append(f"Page {i} • lecture partielle, contrôler les tableaux.")
                    t=""
                if (not t.strip() or (page.images and len(t.strip())<25)) and scans<10:
                    try:
                        scans+=1
                        buf=BytesIO()
                        resolution=min(175, int(3200*72/max(page.width,page.height,1)))
                        if resolution<10: raise ValueError("Page hors dimensions")
                        page.to_image(resolution=resolution).original.save(buf,"PNG")
                        pic(f"Page {i}",buf.getvalue(),True)
                    except Exception:
                        doc["warnings"].append(f"Page {i} • aperçu du scan indisponible.")
                page.close()
    elif ext in (".png",".jpg",".jpeg",".bmp",".webp",".tif",".tiff",".gif"):
        with Image.open(BytesIO(b)) as image:
            if image.width*image.height>24000000: raise ValueError("Image trop grande. Réduire sous 24 mégapixels.")
            frames=getattr(image,'n_frames',1)
            if frames==1: pic(name,b,True)
            else:
                for i in range(min(frames,10)):
                    image.seek(i)
                    if image.width*image.height>24000000: raise ValueError("Image trop grande.")
                    buf=BytesIO()
                    image.convert("RGBA").save(buf,"PNG")
                    pic(f"{name} · {i+1}",buf.getvalue(),True)
                if frames>10: doc["warnings"].append("Dix premières images uniquement.")
    elif ext in (".svg",".emf"):
        pic(name,b)
    else:
        raise ValueError("Format inconnu. Réenregistrer une copie en XLSX, PDF ou CSV.")
    if not count and not doc["images"]:
        raise ValueError("Aucun texte, cellule ou visuel récupérable. Vérifier le format et le chiffrement.")
    if doc["images"] and not count:
        doc["warnings"].append("Aucun texte extrait. Essayez une autre langue OCR ou une image plus nette.")
    if doc["images"]:
        doc["warnings"].append("Images réduites pour l’aperçu. Vérifier les lectures OCR sur les dix premières images.")
    doc["count"] = count
    return doc
