"""Réouverture partielle des PDF C NEXUS 5 avec journal JSON en annexe."""
from io import BytesIO
import json
from pypdf import PdfReader
from .protocol import init, authorize, digest, read
from .coach import evaluate
from .causes import M, WHY, useful

def recover_c(raw):
    if len(raw)>40*1024**2:
        raise ValueError("La limite par document est de 40 Mo.")
    pdf=PdfReader(BytesIO(raw))
    if pdf.is_encrypted or len(pdf.pages)>100:
        raise ValueError("Choisir un PDF non chiffré de 100 pages au plus.")
    pages=[]
    for page in pdf.pages:
        lines=(page.extract_text() or "").splitlines()
        if len(lines)<4 or "A3 NEXUS" not in lines[0] or "IA coach" not in lines[0]:
            raise ValueError("Réouverture réservée à un PDF C NEXUS 5 avec son journal. Pour un autre PDF, utiliser Import intelligent.")
        pages.extend(lines[4:])
    text="\n".join(pages)
    def section(tag):
        part=text.rsplit("\n"+tag+"\n",1)[-1].strip()
        return json.JSONDecoder().raw_decode(part.replace("\n"," "))[0]
    try:
        meta=section("Périmètre initial")
        log=section("Dialogue")
        if not isinstance(meta,dict) or not isinstance(log,list) or len(log)>1000:
            raise ValueError
        if not all(isinstance(meta.get(k),str) for k in ("sujet","indicateur","unite")):
            raise ValueError
        common=authorize(meta,[],True)
        p=init(read("Reprise_C.txt",b"Session C issue du PDF",visual=False))
        p.update(common=common,participant=True,from_pdf=True,
                 trace=[dict(hash=digest(common),event="Journal C extrait du PDF, à relire")])
        for item in log:
            step=item["step"]
            if type(step)!=int or not 0<=step<=6 or not all(isinstance(item[k],str) for k in ("answer","question")):
                raise ValueError
            if item.get("asked") or item.get("field"):
                from .guided import parse
                e=parse(p,step,item["answer"],item.get("asked"),item.get("field"))
            else:
                e=evaluate(step,item["answer"],p["log"],common)
            e.update(question=item["question"],mode="Reprise PDF")
            if item.get("field") in M+WHY: e["field"]=item["field"]
            p["log"].append(e)
        p["step"]=3
        try:
            f=section("Ishikawa")
            chain=section("5 Pourquoi")
            if isinstance(f,dict) and isinstance(chain,list) and len(chain)==5:
                p["m_count"]=5 if len(f)==5 else 6
                def kept(v):
                    return isinstance(v,str) and useful(v) and not v.startswith(("Piste ·","Réponse ","Registre "))
                p["chain"]["C"]=[{k:v for k,v in f.items() if k in M and kept(v)},[v if kept(v) else '' for v in chain]]
        except (ValueError,TypeError):
            pass
        return p
    except (ValueError,KeyError,TypeError,AttributeError,IndexError) as exc:
        raise ValueError("Journal C absent ou illisible. Restaurer le JSON original ou importer le PDF comme document.") from exc


def attach_c(p, raw):
    """Rattache le dialogue à un dossier sans importer de statistiques depuis le PDF."""
    from .protocol import incorporate, save
    from .semantics import norm
    if not p.get("common") or p.get("participant") or p.get("frozen"):
        raise ValueError("Ouvrez le projet principal et lancez l’étude avant de reprendre le dialogue.")
    q = recover_c(raw)
    src = q["common"]["meta"]
    dst = p["common"]["meta"]
    for k in ("sujet","indicateur","unite","initial","cible","sens","perimetre","periode"):
        if src.get(k) in (None, "") and dst.get(k) in (None, ""):
            continue
        if src.get(k)!=dst.get(k) and norm(src.get(k))!=norm(dst.get(k)):
            raise ValueError(f"Le champ « {k} » du PDF diffère du projet. Vérifiez le dossier choisi.")
    q["common"]=p["common"]
    q["trace"][0]["hash"]=digest(q["common"])
    incorporate(p,save(q))
    p["trace"].append({"event":"Reprise du dialogue PDF C, validations à refaire","hash":digest(q["log"])})
