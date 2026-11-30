"""Completa directores faltantes con Wikidata. No modifica los argumentos ni imágenes."""
import argparse
import json
import os
import re
import shutil
from pathlib import Path
from ingestion import API, WD, now
from retrieval import named_labels

ROOT = Path(__file__).resolve().parent.parent if Path(__file__).parent.name == 'src' else Path(__file__).resolve().parent
CATALOG = ROOT / 'data' / 'processed' / 'movies.json'


def director_ids(entity):
    valid = []
    for statement in entity.get('claims', {}).get('P57', []):
        if statement.get('rank') == 'deprecated':
            continue
        value = statement.get('mainsnak', {}).get('datavalue', {}).get('value', {})
        qid = value.get('id', '') if isinstance(value, dict) else ''
        if re.fullmatch(r'Q[1-9]\d*', qid):
            valid.append((statement.get('rank'), qid))
    return list(dict.fromkeys(q for rank, q in valid if rank == 'preferred' or not any(r == 'preferred' for r, _ in valid)))


def resolve_directors(api, record):
    qid = record['movie_id']
    entities = api.get(WD, action='wbgetentities', ids=qid, props='claims|info').get('entities', {})
    entity = entities.get(qid, {})
    if not entity or 'missing' in entity or entity.get('id', qid) != qid:
        raise ValueError('Entidad ausente o redirigida; verificar identidad.')
    ids = director_ids(entity)
    if not ids:
        return [], entity.get('lastrevid')
    data = api.get(WD, action='wbgetentities', ids='|'.join(ids), props='labels', languages='es|en|mul').get('entities', {})
    out = []
    for i in ids:
        labels = data.get(i, {}).get('labels', {})
        # Si no hay nombre ES/EN, consultar todos los idiomas para esta entidad.
        if not any(v.get('value') for v in labels.values()):
            labels = api.get(WD, action='wbgetentities', ids=i, props='labels').get('entities', {}).get(i, {}).get('labels', {})
        fallback = next((v.get('value') for v in labels.values() if v.get('value')), '')
        out.append({'id': i, 'es': labels.get('es', {}).get('value', ''), 'en': labels.get('en', {}).get('value', ''), 'mul': labels.get('mul', {}).get('value', ''), 'fallback': fallback})
    return out, entity.get('lastrevid')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--todos', action='store_true', help='Revisar también películas con directores ya identificados')
    args = parser.parse_args()
    records = json.loads(CATALOG.read_text(encoding='utf-8-sig'))
    pending = [r for r in records if args.todos or not r.get('directors') or any(not named_labels([d]) for d in r['directors'])]
    if not pending:
        print('Todos los directores tienen nombres. No se modificó el catálogo.'); return
    contact = os.environ.get('CINEGURU_CONTACT') or input('Contacto para Wikimedia (correo o URL de perfil): ').strip()
    if not contact or ('@' not in contact and not contact.startswith('https://')):
        parser.error('Indica un contacto válido.')
    api = API(contact)
    changed = 0
    for record in pending:
        try:
            directors, rev = resolve_directors(api, record)
            names = named_labels(directors)
            if not names or len(names) != len(directors):
                print(f"{record['title']}: sin nombre verificable; se conserva el registro.", flush=True); continue
            if record.get('directors') == directors:
                print(f"{record['title']}: ya correcto.", flush=True); continue
            record['directors'] = directors
            record['director_provenance'] = {'source_url': f"https://www.wikidata.org/wiki/{record['movie_id']}#P57", 'license': 'CC0', 'revision_id': rev, 'retrieved_at': now()}
            changed += 1
            print(f"{record['title']}: {', '.join(names)}", flush=True)
        except Exception as exc:
            print(f"{record['title']}: no actualizado ({exc})", flush=True)
            response = getattr(exc, 'response', None)
            if response is not None and response.status_code == 429: break
    if changed:
        backup = CATALOG.with_name('movies.before_directors.json')
        if not backup.exists(): shutil.copy2(CATALOG, backup)
        tmp = CATALOG.with_suffix('.tmp')
        tmp.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
        tmp.replace(CATALOG)
        print(f'Directores reparados: {changed}. Ejecuta indexing.py para sincronizar el manifiesto.')
    else: print('No se modificó el catálogo. Si faltan nombres, revisa los mensajes anteriores.')

if __name__ == '__main__': main()
