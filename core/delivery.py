"""Exports cohérents pour le projet principal et le poste C isolé."""
from io import BytesIO
from zipfile import ZipFile, ZIP_DEFLATED
from .reports import pdf, tables
from .protocol import save

NAMES={"A":"A3_A_Humain.pdf","B":"A3_B_IA_classique.pdf","C":"A3_C_IA_coach.pdf"}

def available(p):
    if p.get("participant"):
        return "C"
    return "ABC" if p.get("common") else "A"

def generate_pdfs(p):
    return {v:pdf(p,v) for v in available(p)}

def package(p, docs, full=False):
    if available(p)!="ABC" or not all(docs.get(v) for v in "ABC"):
        raise ValueError("Le projet principal et les trois fiches sont nécessaires.")
    buf=BytesIO()
    x=csv=None
    with ZipFile(buf,"w",ZIP_DEFLATED) as z:
        for v in "ABC":
            z.writestr(NAMES[v],docs[v])
        if full:
            x,csv=tables(p)
            if p.get("frozen"):
                z.writestr("Comparaison.pdf",pdf(p,"ABC"))
            z.writestr("NEXUS.xlsx",x)
            z.writestr("CSV.zip",csv)
            z.writestr("Projet.json",save(p))
    return x,csv,buf.getvalue()
