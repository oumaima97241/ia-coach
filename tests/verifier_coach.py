"""Essai facultatif avec un PDF C NEXUS 5, jamais envoyé à une API."""
from pathlib import Path
import sys
from streamlit.testing.v1 import AppTest
from core.reports import map6

def run(source):
    app=Path(__file__).resolve().parents[1]/"app.py"
    t=AppTest.from_file(str(app),default_timeout=110).run()
    def ok():
        assert not t.exception,[x.message for x in t.exception]
        assert not t.error,[x.value for x in t.error]
    def click(label):
        next(x for x in t.button if x.label==label).click().run()
        ok()

    t.radio(key='menu').set_value('Historique').run()
    ok()
    t.file_uploader[-1].upload(source.name,source.read_bytes()).run()
    ok()
    click('Reprendre le dialogue')
    count=len(t.session_state['project']['log'])
    click('Ishikawa')
    next(x for x in t.radio if 'Ishikawa' in x.label).set_value(5).run()
    ok()
    assert len(map6(t.session_state['project'],'C')[0])==5
    next(x for x in t.selectbox if x.label=='Branche').set_value('Matière').run()
    ok()
    t.chat_input[0].set_value('Tracer le lot témoin.').run()
    ok()
    assert 'témoin' in map6(t.session_state['project'],'C')[0]['Matière']
    next(x for x in t.radio if 'Ishikawa' in x.label).set_value(6).run()
    ok()
    assert len(map6(t.session_state['project'],'C')[0])==6
    click('Retour au dialogue')
    click('5 Pourquoi')
    next(x for x in t.selectbox if x.label=='Niveau').set_value('Pourquoi 2').run()
    ok()
    t.chat_input[0].set_value("Un retour élastique pourrait apparaître au démoulage.").run()
    ok()
    assert 'démoulage' in map6(t.session_state['project'],'C')[1][1]
    click('Retour au dialogue')
    click('Préparer le PDF C')
    print(f"OK • {count} réponses reprises, bascule 5M/6M, correction, PDF.")

if __name__=="__main__":
    run(Path(sys.argv[1]))
