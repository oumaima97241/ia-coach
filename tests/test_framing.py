"""Régression autonome : python -m unittest tests.test_framing -v."""
import unittest
from pathlib import Path
from core.protocol import authorize, load_files, choose, start, save, restore
from core.framing import issues

BASE = dict(sujet="Augmenter l'efficacité de la ligne 140", indicateur="Efficacité",
            initial=65, cible=80, unite="%", sens="↑", formule="Réalisé / prévu × 100")

class Framing(unittest.TestCase):
    def test_exact_reported_failure(self):
        result = authorize(BASE, [], True)
        self.assertEqual(result["meta"]["initial"], 65)
        self.assertEqual(result["meta"]["cible"], 80)
        self.assertEqual(result["meta"]["formule"], BASE["formule"])

    def test_industrial_vocabulary_allowed(self):
        for field, value in [
            ("sujet","Amélioration continue des performances"),
            ("sujet","Réduire les défauts après collage"),
            ("sujet","Réduction des causes d'arrêts non planifiés"),
            ("formule","Production réalisée / production standard × 100"),
            ("formule","Actual output / planned output × 100"),
            ("indicateur","Coût réalisé par pièce"),
            ("contraintes","Respecter le standard de sécurité et le plan de contrôle"),
            ("perimetre","Poste de vérification après soudage"),
        ]:
            with self.subTest(value=value):
                self.assertFalse(issues(dict(BASE, **{field:value})))
                authorize(dict(BASE, **{field:value}), [], True)

    def test_historical_statements(self):
        for value in ["Cause racine : buse bouchée", "Résultat obtenu : 85 %",
                      "Gain réel : 15 points", "Solution retenue : nouveau gabarit",
                      "La buse a été remplacée", "After countermeasures: 85%",
                      "Root cause: pressure", "Actual savings: 5000",
                      "Étape 5 : solution", "السبب الجذري: خلل"]:
            with self.subTest(value=value):
                fields=dict(BASE, sujet=value)
                self.assertTrue(issues(fields))
                with self.assertRaisesRegex(ValueError,"Description initiale"):
                    authorize(fields, [], True)
    def test_explicit_inequality_target(self):
        from core.reader import read
        from core.semantics import extract
        d=read('cadrage.txt','Project Target: Reduce the scrap rate from 2,74 % to ≤ 0,30%'.encode(),visual=False)
        suggest=extract(d)['suggest']
        self.assertEqual(suggest['initial'],2.74)
        self.assertEqual(suggest['cible'],0.3)
        self.assertEqual(suggest['indicateur'],'Taux de rebut')

    def test_field_specific(self):
        self.assertEqual(issues(dict(BASE, contraintes="Solution retenue : X"))[0][0],
                         "Contraintes connues")
    def test_data_integrity(self):
        for value in [float("nan"),float("inf"),"inconnu",True]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                authorize(dict(BASE, initial=value), [], True)
        self.assertIsNone(authorize(dict(BASE, initial=None),[],True)["meta"]["initial"])
        self.assertEqual(authorize(dict(BASE, cible="105,2"),[],True)["meta"]["cible"],105.2)
    def test_consent_and_duplicate_protection(self):
        with self.assertRaises(ValueError):
            authorize(BASE,[],False)
        with self.assertRaises(ValueError):
            authorize(BASE,[{"id":"same"},{"id":"same"}],True)
    def test_included_examples(self):
        for f in sorted((Path(__file__).resolve().parents[1]/"exemples").glob("*.xlsx")):
            with self.subTest(file=f.name):
                p=load_files([(f.name,f.read_bytes())],visual=False)
                groups=[choose(t,validated=True) for t in p["tables"] if t["status"]=="Initial proposé"]
                c=authorize(p["suggest"],groups,True)
                p["prepared"]=c
                self.assertEqual(restore(save(p))["prepared"],c)
                start(p,c)
                self.assertEqual(p["common"],c)
                self.assertTrue(p["stats"])

if __name__=="__main__":
    unittest.main()
