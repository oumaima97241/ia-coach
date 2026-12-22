"""Lecteurs sans exécution de macros ou de liens distants."""
import json, re, zipfile, io, shutil, subprocess
from pathlib import Path
from lxml import etree as ET

ALIAS = {'.xltx':'.xlsx','.xltm':'.xlsm','.xlt':'.xls','.tab':'.tsv','.psv':'.csv',
         '.log':'.txt','.markdown':'.md','.jfif':'.jpeg','.jpe':'.jpeg','.dib':'.bmp',
         '.ots':'.ods','.ott':'.odt','.otp':'.odp','.xhtml':'.html'}
KNOWN = set('xlsx xlsm xls xlsb ods odt odp fodt fods fodp csv tsv txt md json jsonl ndjson docx docm dotx dotm pptx pptm pps ppsx ppsm potx potm html htm pdf png jpg jpeg bmp webp tif tiff gif svg emf xml doc ppt rtf'.split()) | {s[1:] for s in ALIAS}

def extension(name,b):
    ext = Path(name).suffix.lower()
    if b.startswith(b'%PDF-'):
        return '.pdf'
    if b.startswith(b'PK\x03\x04'):
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            names=set(z.namelist())
            for part,kind in [('xl/workbook.xml','.xlsx'),('xl/workbook.bin','.xlsb'),('word/document.xml','.docx'),('ppt/presentation.xml','.pptx')]:
                if part in names:
                    return kind
            if 'mimetype' in names and z.getinfo('mimetype').file_size < 200:
                mime=z.read('mimetype')
                for label,suffix in [(b'spreadsheet','.ods'),(b'presentation','.odp'),(b'text','.odt')]:
                    if label in mime:
                        return suffix
    header=b[:400].lower().lstrip(b'\xef\xbb\xbf \t\r\n')
    if header.startswith((b'<html', b'<!doctype html', b'<table')):
        return '.html'
    if header.startswith(b'<?xml') and ext in ('.xls','.doc'):
        return '.xml'
    if header.startswith(b'{\\rtf'):
        return '.rtf'
    return ALIAS.get(ext,ext)

def records(obj,grid):
    def scalar(x):
        return json.dumps(x,ensure_ascii=False) if isinstance(x,(list,dict)) else x
    def block(n,o):
        if isinstance(o,dict):
            if o and all(isinstance(x,list) for x in o.values()) and len({len(x) for x in o.values()})==1:
                grid(n,[list(o)]+[[scalar(v) for v in r] for r in zip(*o.values())])
                return
            o=[o]
        if not isinstance(o,list): o=[o]
        if o and all(isinstance(x,dict) for x in o):
            cols=list(dict.fromkeys(k for row in o for k in row))
            if len(cols)*len(o)>1_000_000: raise ValueError("JSON trop dispersé. Scindez les enregistrements.")
            grid(n,[cols]+[[scalar(r.get(k)) for k in cols] for r in o])
        elif all(isinstance(x,list) for x in o):
            grid(n,([scalar(v) for v in r] for r in o))
        else:
            grid(n,([scalar(r)] for r in o))
    if isinstance(obj,dict) and any(isinstance(x,list) and x and isinstance(x[0],(dict,list)) for x in obj.values()):
        meta={}
        for k,x in obj.items():
            if isinstance(x,list) and x and isinstance(x[0],(dict,list)):
                block(k,x)
            else: meta[k]=x
        if meta: block('Champs',meta)
    else: block('Données',obj)

def xml_data(b, new, put, lines, grid, odf=False):
    root=ET.fromstring(b,parser=ET.XMLParser(resolve_entities=False,no_network=True,load_dtd=False))
    if root.getroottree().docinfo.doctype:
        raise ValueError("XML avec déclaration DTD non pris en charge.")
    def attr(node,key,default=''):
        return next((v for k,v in node.attrib.items() if k.split('}')[-1]==key),default)
    def text(node):
        return ''.join(node.itertext()).strip()
    if odf:
        from openpyxl.utils import get_column_letter
        paragraphs = [text(x) for x in root.xpath('//*[local-name()="p" or local-name()="h"][not(ancestor::*[local-name()="table"])]')]
        if paragraphs: lines("Document", '\n'.join(paragraphs))
        for n,tab in enumerate(root.iter('{*}table'),1):
            s=new(attr(tab,'name') or f'Tableau {n}')
            i=1
            for r in tab.iter('{*}table-row'):
                repeat=int(attr(r,'number-rows-repeated','1'))
                cells=[]
                j=1
                for c in r:
                    if not isinstance(c.tag,str) or c.tag.split('}')[-1] not in ('table-cell','covered-table-cell'): continue
                    width=int(attr(c,'number-columns-repeated','1'))
                    val=attr(c,'value') or attr(c,'date-value') or attr(c,'time-value') or attr(c,'boolean-value') or attr(c,'string-value') or text(c)
                    formula=attr(c,'formula')
                    if val or formula:
                        if width<1 or repeat<1 or width*repeat>300000 or j+width>16385 or i+repeat>1048577:
                            raise ValueError("Plage OpenDocument trop grande.")
                        typ=attr(c,'value-type')
                        if typ in ('float','percentage','currency') and attr(c,'value'): val=float(val)
                        cells.append((j,width,val if val!='' else None,'%' if typ=='percentage' and isinstance(val,float) else '',formula))
                    j+=width
                if cells:
                    for ri in range(i,i+repeat):
                        for j,width,val,fmt,form in cells:
                            for col in range(j,j+width):
                                put(s,f'{get_column_letter(col)}{ri}',val,fmt,form or None)
                i+=repeat
        return
    if root.tag.split('}')[-1]=='Workbook':
        for n,ws in enumerate(root.iter('{*}Worksheet'),1):
            grid(attr(ws,'Name') or f'Feuille {n}',([text(c) for c in row.findall('{*}Cell')] for row in ws.iter('{*}Row')))
    else:
        rows=[]
        for el in root:
            if not isinstance(el.tag,str): continue
            row={k.split('}')[-1]:v for k,v in el.attrib.items()}
            row.update({c.tag.split('}')[-1]:text(c) for c in el if isinstance(c.tag,str)})
            rows.append(row or {'Champ':el.tag.split('}')[-1],'Valeur':text(el)})
        records(rows or [text(root)],grid)

def old_document(b,ext):
    exe=shutil.which('antiword' if ext=='.doc' else 'catppt')
    if exe is None:
        raise ValueError("Ancien format binaire. Dans Office, enregistrer une copie en DOCX, PPTX ou PDF.")
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/('source'+ext)
        path.write_bytes(b)
        result=subprocess.run([exe,str(path)],capture_output=True,timeout=25,cwd=d)
    if result.returncode or not result.stdout.strip():
        raise ValueError("Document non extrait. Exporter une copie en PDF.")
    return result.stdout.decode('utf8','replace')

def rtf_text(data):
    # RTF simple, caractères accentués et sauts de lignes. Les objets binaires sont ignorés.
    text=data.decode('cp1252','replace')
    stack=[]
    skip=False
    out=[]
    for m in re.finditer(r"\\([a-zA-Z]+)(-?\d+)? ?|\\'([0-9a-fA-F]{2})|\\(.)|([{}])|([^{}\\\r\n]+)",text):
        tag,arg,h,sym,brace,raw=m.groups()
        if brace=='{': stack.append(skip)
        elif brace=='}': skip=stack.pop() if stack else False
        elif sym=='*' or tag in ('fonttbl','colortbl','stylesheet','info','pict','object','header','footer','fldinst'): skip=True
        elif skip: continue
        elif h: out.append(bytes.fromhex(h).decode('cp1252','replace'))
        elif tag in ('par','line','row'): out.append('\n')
        elif tag in ('tab','cell'): out.append('\t')
        elif tag=='u' and arg: out.append(chr(int(arg)%65536))
        elif sym in ('{','}','\\'):out.append(sym)
        elif raw: out.append(raw)
    return ''.join(out).encode('utf8','replace').decode()
