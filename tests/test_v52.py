import unittest,io,zipfile
from pathlib import Path
from pypdf import PdfReader
from core import delivery, guided as gd
from core.reports import map6,sheet
from core.protocol import participant,save,restore
from core.semantics import HEAD
from tests.test_platform import launch
from streamlit.testing.v1 import AppTest

class Flow52(unittest.TestCase):
    def test_bundle_before_close(self):
        p=launch()
        p['overrides']['A']={HEAD[0]:'Texte humain conservé'}
        self.assertFalse(p.get('frozen'))
        docs=delivery.generate_pdfs(p)
        bundle=delivery.package(p,docs)[2]
        with zipfile.ZipFile(io.BytesIO(bundle)) as archive:
            self.assertEqual(set(archive.namelist()),set(delivery.NAMES.values()))
            for v,name in delivery.NAMES.items():
                reader=PdfReader(io.BytesIO(archive.read(name)))
                first=reader.pages[0]
                self.assertEqual(len([h for h in HEAD if h in first.extract_text()]),9)
                self.assertGreater(float(first.mediabox.width),float(first.mediabox.height))
                self.assertGreater(len(reader.pages),1)
                if v=="A":
                    self.assertIn('Texte humain conservé',first.extract_text())
                else:
                    self.assertNotIn('Texte humain conservé',first.extract_text())

    def test_isolation(self):
        p=launch()
        q=restore(participant(p))
        self.assertEqual(delivery.available(q),"C")
        with self.assertRaises(ValueError):
            delivery.package(q,delivery.generate_pdfs(q))
        self.assertNotIn('Texte humain',str(q['history']))

    def test_short(self):
        p=launch()
        for step,key,text in [(0,'constat','Courbure'),(4,'budget','2000 MAD'),(6,'surveillance','Hebdomadaire'),(4,'pilote','Méthodes'),(4,'délai','7 jours'),(6,'formation','Trois cycles seul')]:
            e=gd.parse(p,step,text,key)
            self.assertFalse(e["flags"])
            self.assertIn(key,e['hits'])
            gd.record(p,e,gd.question(p,step,key))
            self.assertNotIn(key,gd.outstanding(p,step))
        self.assertNotIn('cible',gd.outstanding(p,2))
        self.assertEqual(gd.intent("Je ne sais pas"),'later')
        self.assertEqual(gd.intent("plus simple"),'rephrase')

    def test_skip(self):
        p=launch()
        k=gd.outstanding(p,0)[0]
        gd.defer(p,0,k)
        p=restore(save(p))
        self.assertNotIn(k,gd.queue(p,0)[0])
        self.assertIn(k,gd.queue(p,0)[1])
        self.assertFalse(p["log"])
        gd.defer(p,0,k,False)
        self.assertIn(k,gd.queue(p,0)[0])

    def test_dynamic(self):
        p=launch()
        e=gd.parse(p,3,'Le guidage est trop lâche',field='Pourquoi 1')
        gd.record(p,e,'Pourquoi ?')
        self.assertIn("guidage",map6(p,'C')[1][1])
        gd.record(p,gd.parse(p,3,"La bague semble usée",field="Pourquoi 1"),"Pourquoi ?",replace=0)
        self.assertIn("bague",map6(p,'C')[1][1])
        self.assertNotIn("guidage",map6(p,'C')[1][1])

    def test_ui(self):
        t=AppTest.from_file(str(Path(__file__).resolve().parents[1]/'app.py'),default_timeout=60)
        t.session_state['project']=launch()
        t.session_state['jump']='C · IA coach'
        t.run()
        def ok():
            self.assertFalse(t.exception,[x.message for x in t.exception])
            self.assertFalse(t.error,[x.value for x in t.error])
        def click(label):
            next(x for x in t.button if x.label.startswith(label)).click().run()
            ok()
        def nav(name):
            t.radio(key='menu').set_value(name).run()
            ok()
        ok()
        self.assertNotIn('Investigation',t.radio(key='menu').options)
        click("Reformuler")
        click("Plus tard")
        t.chat_input[0].set_value("Poste 12").run()
        ok()
        click('Mes réponses')
        t.text_area[0].set_value('Poste 5').run()
        click('Enregistrer la correction')
        self.assertEqual(t.session_state['project']['log'][0]['answer'],'Poste 5')
        for step in (1,2,3,4,5,6,0):
            next(z for z in t.selectbox if z.label=="Étape").set_value(step).run()
            ok()
            self.assertEqual(t.session_state['project']['step'],step)
            for label in ("Ishikawa","5 Pourquoi"):
                self.assertEqual(any(b.label==label for b in t.button),True)
            self.assertFalse(any("Piste ·" in x.value for x in t.text))
        nav("A · Expert humain")
        t.text_area[0].set_value("Observation initiale saisie par l’équipe")
        click('Enregistrer la rubrique')
        self.assertIn("Observation initiale",sheet(t.session_state["project"],"A")[HEAD[0]])
        nav('Exports A3')
        self.assertEqual(set(t.session_state['pdfs']),set('ABC'))
        self.assertFalse(t.session_state["project"].get("frozen"))
        self.assertIsNone(zipfile.ZipFile(io.BytesIO(t.session_state['three'])).testzip())

    def test_attach_dialogue(self):
        from core.reprise import attach_c
        from core.reports import pdf
        from copy import deepcopy
        p=launch()
        q=deepcopy(p)
        gd.record(q,gd.parse(q,0,"Courbure","constat"),"Quel défaut ?")
        blob=pdf(q,"C")
        saved=deepcopy(p["history"])
        attach_c(p,blob)
        self.assertEqual(p["log"][0]["answer"],"Courbure")
        self.assertEqual(p["history"],saved)
        self.assertEqual(delivery.available(p),"ABC")
        with self.assertRaises(ValueError):
            attach_c(p,blob)
        other=launch()
        other['common']['meta']['cible']=49
        with self.assertRaises(ValueError):
            attach_c(other,blob)
