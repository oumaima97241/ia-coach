"""Essai d'interface local via le moteur Streamlit, jamais d'envoi API."""

from streamlit.testing.v1 import AppTest
from pathlib import Path
import sys


def run(file=None, full=True):
    t = AppTest.from_file(
        str(Path(__file__).with_name("app.py")), default_timeout=110
    ).run()

    def ok():
        assert not t.exception, [e.message for e in t.exception]
        assert not t.error, [e.value for e in t.error]

    def click(text):
        btn = next((b for b in t.button if b.label == text), None)
        assert btn and not btn.disabled, (text, [b.label for b in t.button])
        btn.click().run()
        ok()

    def nav(i):
        rad = t.radio(key="menu")
        names=["Accueil","Import intelligent","Diagnostic de lecture","Dossier industriel","A · Expert humain","B · IA classique","C · IA coach","Investigation","Analyse financière","Comparaison","Exports A3","Historique","Paramètres"]
        if names[i] not in rad.options:
            t.toggle(key="adv_switch").set_value(True).run()
            rad=t.radio(key="menu")
        rad.set_value(names[i]).run()
        ok()

    ok()
    if file:
        click("Importer une fiche A3")
        t.file_uploader[0].upload(file.name, file.read_bytes()).run()
        ok()
        click("Lire les documents")
    else:
        click("Ouvrir la démonstration")
    click("Ouvrir le dossier industriel")
    for text in ["J’ai vérifié", "Je valide les informations"]:
        for ch in list(t.checkbox):
            if ch.label.startswith(text):
                ch.check()
        t.run()
        ok()
    click("Valider le dossier")
    project = t.session_state["project"]
    assert (
        project["prepared"]
        and not project["common"]
        and not project["stats"]
        and not project["log"]
    )
    from core.protocol import save, restore

    assert restore(save(project))["prepared"] == project["prepared"]
    if not file:
        click("Modifier le dossier")
        for chk in list(t.checkbox):
            if chk.label.startswith(("Je valide les informations", "J’ai vérifié")):
                chk.check()
        t.run()
        ok()
        click("Valider le dossier")
    click("Lancer l’étude")
    assert t.session_state["project"]["common"] and t.session_state["project"]["stats"]
    nav(6)
    t.chat_input[0].set_value("La pièce est déformée après le formage.").run()
    ok()
    assert len(t.session_state["project"]["log"]) == 1
    nav(5)
    if full:
        for j in (6, 7, 8, 9, 10, 11, 12):
            nav(j)
        nav(9)
        t.checkbox[-1].check().run()
        ok()
        click("Clôturer B et C")
        nav(4)
        nav(10)
        click("Préparer le dossier complet")
        assert len(t.session_state["outputs"][-1]) > 5000
    print("AppTest OK", file.name if file else "Démo")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        for f in sys.argv[1:]:
            run(Path(f))
    else:
        run(full=False)
