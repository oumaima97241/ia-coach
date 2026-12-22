"""Lanceur Windows. Les paquets restent dans le profil utilisateur."""
from pathlib import Path
import os, sys, subprocess, socket, struct

ROOT=Path(__file__).resolve().parent

def open_port():
    for port in range(8501,8521):
        with socket.socket() as s:
            try:
                s.bind(("127.0.0.1",port))
                return port
            except OSError:
                continue
    raise RuntimeError("Fermez les anciennes sessions Streamlit.")

def run():
    os.chdir(ROOT)
    for item in ["app.py","core/reader.py","core/guided.py","core/delivery.py","requirements.txt"]:
        if not Path(item).is_file():
            raise SystemExit("Fichier absent : "+item+". Utilisez Extraire tout.")
    if sys.version_info[:2]!=(3,12) or struct.calcsize("P")!=8:
        raise SystemExit("Python 3.12 x64 requis pour le lanceur.")
    base=Path(os.environ.get("LOCALAPPDATA",Path.home()))
    dest=base/"A3_NEXUS_52"/"site-packages"
    previous=base/"A3_NEXUS_51"/"libs"
    env=dict(os.environ,NEXUS_LOCAL="1",STREAMLIT_GLOBAL_DEVELOPMENT_MODE="false",PYTHONNOUSERSITE="1")
    py=sys.executable
    check="import streamlit,plotly,openpyxl,pdfplumber,reportlab,sklearn,pandas,pyarrow,python_calamine,docx,pptx,pypdf,arabic_reshaper,bidi.algorithm,rapidocr_onnxruntime; import core.guided,core.delivery"
    for folder in [dest,previous]:
        env["PYTHONPATH"]=str(folder)
        if folder.exists() and subprocess.run([py,"-c",check],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0:
            break
    else:
        dest.mkdir(parents=True,exist_ok=True)
        env["PYTHONPATH"]=str(dest)
        options=["--no-index","--find-links","wheels_win312"] if Path("wheels_win312").is_dir() else ["--timeout","300","--retries","8"]
        print("Installation des dependances...",flush=True)
        subprocess.check_call([py,"-m","pip","install","--disable-pip-version-check","--upgrade","--target",str(dest),*options,"-r","requirements.txt"])
        subprocess.check_call([py,"-c",check],env=env)
    port=open_port()
    print(f"A3 NEXUS 5.2   http://127.0.0.1:{port}   Gardez cette fenetre ouverte.",flush=True)
    return subprocess.call([py,"-m","streamlit","run","app.py","--global.developmentMode=false",
                            "--server.address=127.0.0.1","--server.port="+str(port),
                            "--browser.serverAddress=127.0.0.1","--browser.serverPort="+str(port),
                            "--server.headless=false","--browser.gatherUsageStats=false"],env=env)

if __name__=="__main__":
    try:
        sys.exit(run())
    except KeyboardInterrupt:
        pass
    except (OSError,RuntimeError,subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
