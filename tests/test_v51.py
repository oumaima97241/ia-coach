"""Régressions 5.1. Les cas de test sont fictifs."""
import io, json, shutil, unittest, zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader
from openpyxl import load_workbook
from core import causes
from core.analysis import M
from core.coach import evaluate, diagrams, synthesis
from core.protocol import save, restore, participant, incorporate, load_files
from core.reports import map6, pdf, tables
from core.reader import read
from core.reprise import recover_c
from tests.test_platform import launch


def answer(p,text,step=3,**extra):
    e=evaluate(step,text,p["log"],p["common"])
    p["log"].append(dict(e,question="Quelle explication ?",**extra))


class CoachTests(unittest.TestCase):
    def test_free_text(self):
        p=launch()
        answer(p,"Une courbure apparaît après formage.",0)
        answer(p,"Une pression instable pourrait modifier la courbure.")
        fish,chain=map6(p,"C")
        self.assertIn("Réponse 2",fish["Machine"])
        self.assertIn("élastique",chain[1])
        self.assertEqual((len(fish),len(set(chain))),(6,5))
        self.assertNotIn("Non renseigné",str([fish,chain]))
        before=map6(p,"C")
        p["register"]["B"]=[{"Hypothèse":"Une panne répétée"}]
        p["history"]={"Référence":"serrage défectueux"}
        self.assertEqual(before,map6(p,"C"))

    def test_line_labels(self):
        p=launch()
        answer(p,"Machine : outil usé ; Matiere: lots mélangés\nMéthode : cycle court\nMain-d'oeuvre: formation à vérifier\nMilieu : humidité\nMesure : étalonnage\nPourquoi 2 : durée de vie dépassée\nPourquoi 4: standard incomplet")
        f,ch=map6(p,'C')
        self.assertTrue(all('Réponse 1' in f[k] for k in M))
        self.assertIn('durée de vie',ch[1])
        self.assertIn('standard incomplet',ch[3])
        self.assertIn('Piste',ch[0])

    def test_user_field(self):
        p=launch()
        answer(p,"Positionnement incorrect",field=M[3])
        answer(p,"Le maintien est trop court",field="Pourquoi 3")
        f,ch=map6(p,"C")
        self.assertIn("Positionnement",f[M[3]])
        self.assertIn("maintien",ch[2])
        self.assertIn("maintien",causes.question("Pourquoi 4","courbure",ch))

    def test_manual_and_session(self):
        p=launch()
        c=restore(participant(p))
        f,ch=map6(c,"C")
        f['Mesure']="Comparateur 7"
        ch[2]="Texte utilisateur"
        causes.save_edits(c,f,ch,diagrams(c,"C"))
        c['m_count']=5
        self.assertNotIn('Mesure',map6(c,'C')[0])
        incorporate(p,save(c))
        self.assertEqual(len(map6(p,"C")[0]),5)
        p['m_count']=6
        f,ch=map6(restore(save(p)),"C")
        self.assertEqual(f["Mesure"],"Comparateur 7")
        self.assertEqual(ch[2],"Texte utilisateur")

    def test_old_blanks(self):
        p=launch()
        p['chain']['C']=[dict.fromkeys(M,'Non renseigné'),['']*5]
        answer(p,'Nous suspectons un problème de serrage.')
        f,ch=map6(p,'C')
        self.assertNotIn('Non renseigné',str(f))
        self.assertIn('couple',str(ch))

    def test_finance(self):
        p=launch()
        answer(p,'Le comparateur de l’ingénieur est à vérifier.')
        self.assertEqual(synthesis(p)['Bilan financier'],'Non renseigné')
        answer(p,'Budget prévu de 540 EUR.',4)
        self.assertIn('540',synthesis(p)['Bilan financier'])

    def test_export_and_reopen(self):
        p=launch()
        p["m_count"]=5
        answer(p,'Une pression de formage instable pourrait causer une courbure.')
        answer(p,'Durée de maintien variable',field='Pourquoi 3')
        raw=pdf(p,'C')
        page=PdfReader(io.BytesIO(raw)).pages[1]
        self.assertGreater(page.mediabox.width,page.mediabox.height)
        body=page.extract_text()
        self.assertNotIn("Non renseigné",body)
        self.assertIn('5M',body)
        self.assertIn('Pourquoi 5',body)
        restored=recover_c(raw)
        self.assertEqual(len(restored["log"]),2)
        self.assertEqual(map6(restored,"C"),map6(p,"C"))
        x,csv=tables(p)
        book=load_workbook(io.BytesIO(x))
        self.assertEqual(book['5M C'].max_row,6)
        self.assertIn('maintien',book['Pourquoi C']['B4'].value)
        self.assertIn('Pourquoi C.csv',zipfile.ZipFile(io.BytesIO(csv)).namelist())

    def test_unrelated_pdf(self):
        with self.assertRaises(ValueError): recover_c(pdf(launch(),'A'))


class Formats(unittest.TestCase):
    def test_json(self):
        for obj in ({"Objectif":0.15},[1,2],[["nom","nombre"],["A",5]],{"lignes":[{"label":"B","val":2}],"titre":"panne"},{"colonne":[1,2]}):
            self.assertGreater(read('f.json',json.dumps(obj).encode())['count'],0)
        for ext in ('jsonl','ndjson'):
            self.assertEqual(read('f.'+ext,b'{"col":1}\n{"col":2}')['count'],3)

    def test_delimited(self):
        for enc in ('utf-16','cp1252','utf-8-sig'):
            d=read("f.csv",'sep=;\nDéfaut;Valeur\nPli;0,15'.encode(enc))
            self.assertEqual(d['sheets'][0]['cells']['B2']['v'],'0,15')
        for suffix in ['psv','tsv','tab','txt','log','md','markdown']:
            self.assertGreater(read('a.'+suffix,b'Code\tValeur\nA\t5\nB\t7')['count'],0)

    def test_xml_html(self):
        for name,data in [('legacy.xls',b'<html><body><table><tr><td>ABC</td></tr></table></body></html>'),
            ('a.xml',b'<lots><lot><nom>ABC</nom><n>8</n></lot></lots>'),
            ('a.rtf',br'{\rtf1\ansi ABC\par Document}'),
            ('a.svg',b'<svg><text>ABC</text></svg>')]:
            self.assertIn("ABC",str(read(name,data)['sheets']))
        with self.assertRaises(ValueError): read("a.xml",b"<!DOCTYPE test><test>x</test>")

    def test_open_document(self):
        data=b'<document><p>Volume</p><table name="S"><table-row><table-cell value-type="percentage" value="0.0015"/></table-row></table></document>'
        for ext in ('fodt','fods','fodp'):
            d=read('a.'+ext,data)
            self.assertEqual(d['sheets'][1]['cells']['A1']['v'],0.15)
        b=io.BytesIO()
        with zipfile.ZipFile(b,'w') as z: z.writestr('content.xml',data)
        for ext in ('odt','odp','ods'):
            self.assertEqual(read('a.'+ext,b.getvalue())['count'],2)

    def test_zip(self):
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w') as z:
            z.writestr('poste/data.csv','Article;Quantité\nA;11')
        self.assertEqual(read('a.zip',out.getvalue(),member='poste/data.csv')['count'],4)

    def test_bad_file(self):
        files=[("ref.txt",b'Un poste'),("bad.xlsx",b'broken')]
        self.assertIn('bad.xlsx',str(load_files(files)['doc']['warnings']))
        with self.assertRaises(ValueError): load_files(files[::-1])
        with self.assertRaises(ValueError): read("vide.txt",b"")
        with self.assertRaises(ValueError): read("inconnu.zz",b"xyz")

    def test_images(self):
        im=Image.new('RGB',(120,50),'white')
        for ext,kind in [('jpg','JPEG'),('png','PNG'),('bmp','BMP'),('gif','GIF'),('webp','WEBP'),('tiff','TIFF')]:
            b=io.BytesIO()
            im.save(b,kind)
            self.assertEqual(len(read('doc.'+ext,b.getvalue(),visual=False)['images']),1)
        b=io.BytesIO()
        im.save(b,'TIFF',save_all=True,append_images=[im])
        self.assertEqual(len(read('doc.tif',b.getvalue(),visual=False)['images']),2)

    @unittest.skipUnless(shutil.which('tesseract') and Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf').exists(),'Test Tesseract Linux')
    def test_ocr(self):
        im=Image.new('RGB',(920,180),'white')
        ImageDraw.Draw(im).text((35,50),'QUALITY REPORT 12345',font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',53),fill='black')
        for ext in ('PNG','PDF'):
            b=io.BytesIO()
            im.save(b,ext)
            self.assertIn('12345',str(read('test.'+ext,b.getvalue(),lang='eng')['sheets']))
