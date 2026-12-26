#!/usr/bin/env python3
"""Append an explicitly approved Recipe Keeper text block to Prilliant's catalog."""
from __future__ import annotations
import argparse, json, os, re, shutil, tempfile, unicodedata
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
TRIAL_STATES = ('Ausprobiert', 'Noch ausprobieren', 'Noch zuordnen')

def slug(title: str) -> str:
    title = title.lower().translate(str.maketrans({'ä':'ae','ö':'oe','ü':'ue','ß':'ss'}))
    title = ''.join(c for c in unicodedata.normalize('NFD', title) if not unicodedata.combining(c))
    return re.sub(r'[^a-z0-9]+','-',title).strip('-')

def strip_heading(s: str) -> str:
    return re.sub(r'^#{1,6}\s*','',s).strip().rstrip(':')

def parse_recipe(raw: str) -> dict:
    lines = raw.strip().splitlines()
    if lines and lines[0].startswith('```'):
        lines = lines[1:]
        if lines and lines[-1].strip().startswith('```'): lines=lines[:-1]
    first = next((i for i,l in enumerate(lines) if l.strip()), None)
    if first is None: raise ValueError('Keine Rezeptdaten.')
    title=strip_heading(lines[first])
    if not title: raise ValueError('Titel fehlt.')
    fields, ingredients, directions, notes={},[],[],[]
    section='meta'
    for l in lines[first+1:]:
        l=l.strip()
        if not l: continue
        key=strip_heading(l).lower()
        if key in ['zutaten','ingredients']: section='ingredients'; continue
        if key in ['zubereitung','directions','anleitung']: section='directions'; continue
        if key in ['notes','notizen','hinweise','notes / hinweise']: section='notes'; continue
        if section=='meta':
            if ':' not in l: continue
            k,v=l.split(':',1); fields[k.strip().strip('*').lower()]=v.strip().strip('*')
        elif section=='ingredients': ingredients.append(re.sub(r'^[-•]\s*','',l))
        elif section=='directions': directions.append(re.sub(r'^(?:\d+[.)]|[-•])\s*','',l))
        elif section=='notes': notes.append(re.sub(r'^[-•]\s*','',l))
    if not ingredients or not directions: raise ValueError('Zutaten und Zubereitung müssen vorhanden sein.')
    def split_field(s): return [v.strip() for v in re.split(r'[,;]',s or '') if v.strip()]
    return {'id':slug(title),'title':title,'course':fields.get('rezeptart',''),
            'categories':split_field(fields.get('kategorien','')),
            'collections':split_field(fields.get('sammlung','')) or ['Meine Rezepte'],
            'yield_':fields.get('portionen',''),'description':fields.get('beschreibung',''),
            'trial_status':fields.get('erprobung','Noch zuordnen') or 'Noch zuordnen',
            'prep_time':fields.get('vorbereitung',''),'salt_time':fields.get('salzzeit',''),
            'fermentation_time':fields.get('gärdauer',''),'cook_time':fields.get('kochzeit',''),
            'ingredients':ingredients,'directions':directions,'notes':'\n\n'.join(notes),'review_note':''}

def check_catalog(path: Path) -> list:
    data=json.loads(path.read_text(encoding='utf-8'))
    ids=set(); titles=set()
    for r in data:
        if not r.get('id') or r['id'] in ids: raise ValueError(f'Fehlende oder doppelte ID: {r.get("title")}')
        if not r.get('title') or r['title'].casefold() in titles: raise ValueError(f'Fehlender oder doppelter Titel: {r.get("title")}')
        ids.add(r['id']); titles.add(r['title'].casefold())
        if r.get('trial_status', 'Noch zuordnen') not in TRIAL_STATES: raise ValueError(f'Ungültige Erprobung: {r["title"]}')
        if not r.get('group') or not r.get('image'): raise ValueError(f'Gruppe/Bild fehlt: {r["title"]}')
        rel=Path(r['image'])
        if rel.is_absolute() or '..' in rel.parts or rel.parts[0]!='images':
            raise ValueError(f'Ungültiger Bildpfad: {r["title"]}')
        if not (path.parent/rel).is_file(): raise ValueError(f'Bilddatei fehlt: {r["image"]}')
        if (not r.get('ingredients') or not r.get('directions')) and not r.get('review_note'):
            raise ValueError(f'Unvollständiges Rezept ohne Prüfhinweis: {r["title"]}')
    return data

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recipe',nargs='?',type=Path,help='Recipe-Keeper-Textdatei / Markdown')
    parser.add_argument('--catalog',type=Path,default=ROOT/'recipes.json')
    parser.add_argument('--image',type=Path,help='JPG/PNG/WebP des Gerichts')
    parser.add_argument('--group',help='Kategorie für die Anzeige, z. B. Fermentierung')
    parser.add_argument('--collection',help='Sammlung (optional)')
    parser.add_argument('--erprobung',choices=TRIAL_STATES,help='Erprobungsstatus; ohne Angabe aus dem Rezeptblock, sonst Noch zuordnen')
    parser.add_argument('--symbolfoto',action='store_true',help='KI-generiertes Symbolfoto kennzeichnen')
    parser.add_argument('--source-url')
    parser.add_argument('--notion-url')
    parser.add_argument('--check',action='store_true',help='Nur Bestand prüfen')
    a=parser.parse_args()
    data=check_catalog(a.catalog)
    if a.check:
        print(f'{len(data)} Rezepte gültig; alle Bildpfade vorhanden.');return
    if not a.recipe or not a.image or not a.group or not a.group.strip():
        parser.error('Rezeptdatei, --image und --group sind erforderlich.')
    r=parse_recipe(a.recipe.read_text(encoding='utf-8'))
    if any(x['id']==r['id'] or x['title'].casefold()==r['title'].casefold() for x in data):
        raise SystemExit('Rezept schon vorhanden. Bestehende Einträge werden nicht überschrieben.')
    if a.collection:r['collections']=[a.collection]
    if a.erprobung:r['trial_status']=a.erprobung
    if r['trial_status'] not in TRIAL_STATES:parser.error('Erprobung muss Ausprobiert, Noch ausprobieren oder Noch zuordnen sein.')
    r['group']=a.group.strip()
    ext=a.image.suffix.lower()
    if ext not in ['.jpg','.jpeg','.png','.webp'] or not a.image.is_file():parser.error('Bilddatei muss eine vorhandene JPG/PNG/WebP sein.')
    name=('symbol-' if a.symbolfoto else '')+r['id']+ext
    dest=a.catalog.parent/'images'/name;r['image']='images/'+name
    if a.symbolfoto:r['image_kind']='ki-symbolfoto'
    for key,value in [('source_url',a.source_url),('notion_url',a.notion_url)]:
        if value:
            if urlparse(value).scheme!='https' or not urlparse(value).netloc:parser.error(key+' muss eine HTTPS-URL sein.')
            r[key]=value
    if dest.exists() and dest.resolve()!=a.image.resolve():raise SystemExit('Bildpfad bereits vorhanden. Nichts überschrieben.')
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.resolve()!=a.image.resolve():shutil.copy2(a.image,dest)
    tmp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=a.catalog.parent,delete=False) as f:
            tmp=Path(f.name);json.dump(data+[r],f,ensure_ascii=False,indent=2);f.write('\n')
        os.replace(tmp,a.catalog)
    finally:
        if tmp and tmp.exists():tmp.unlink()
    print(f'{r["title"]} ergänzt. {len(data)+1} Rezepte. Noch nicht veröffentlicht; Änderungen prüfen und freigeben.')

if __name__=='__main__':main()
