"""Prueba aislada del indexador de CineGuru. No abre ni modifica el Chroma de produccion."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parent.parent
CATALOG = ROOT / 'data' / 'processed' / 'movies.json'
INDEXER = ROOT / 'src' / 'indexing.py'
OUT = ROOT / 'evaluacion' / 'resultados_mantenimiento.json'
INSPECT = r'''
import chromadb, json, sys
from pathlib import Path
root = Path(sys.argv[1]); name = sys.argv[2]
client = chromadb.PersistentClient(path=str(root / 'chroma_db'))
c = client.get_collection(name=name, embedding_function=None)
rows = c.get(include=['metadatas', 'documents'])
print(json.dumps({'count': c.count(), 'rows': [{'id': i, 'meta': m, 'doc': d} for i,m,d in zip(rows['ids'], rows['metadatas'], rows['documents'])]}, ensure_ascii=True))
'''

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def require(condition, message):
    if not condition:
        raise RuntimeError(message)
    print('OK | ' + message, flush=True)
    return message

def write_catalog(root, records):
    p = root / 'data' / 'processed' / 'movies.json'
    p.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
    return sha(p.read_bytes())

def index(root):
    subprocess.run([sys.executable, str(root / 'src' / 'indexing.py'), '--consulta', 'exploracion espacial'], cwd=root, check=True)
    return json.loads((root / 'data' / 'processed' / 'index_manifest.json').read_text(encoding='utf-8-sig'))

def inspect(root, name):
    result = subprocess.run([sys.executable, '-c', INSPECT, str(root), name], cwd=root, check=True, capture_output=True, text=True, encoding='utf-8')
    return json.loads(result.stdout.strip().splitlines()[-1])

def qids(data):
    return {r['meta']['movie_id'] for r in data['rows']}

def main():
    # Se usan archivos de catalogo en lectura, nunca la base vectorial principal.
    raw = CATALOG.read_bytes()
    active_manifest = CATALOG.with_name('index_manifest.json')
    manifest_before = active_manifest.read_bytes()
    records = json.loads(raw.decode('utf-8-sig'))
    chosen = []
    for r in records:
        d = r.get('narrative') or {}
        if all(d.get(k) for k in ('plot','source','source_url','license')):
            chosen.append(r)
        if len(chosen) == 3:
            break
    if len(chosen) != 3:
        raise RuntimeError('Se requieren tres peliculas con argumentos y procedencia.')
    a,b,c = chosen
    updated = copy.deepcopy(a)
    # Cambio sintetico SOLO en la copia temporal, no es informacion cinematografica real.
    updated['narrative']['plot'] += '\nMarca sintetica de prueba de mantenimiento, no perteneciente al argumento original.'
    new_hash = sha(updated['narrative']['plot'].encode('utf-8'))
    updated['narrative']['content_hash'] = new_hash
    checks = []
    with tempfile.TemporaryDirectory(prefix='cineguru_mantenimiento_') as tmp:
        root = Path(tmp)
        (root / 'src').mkdir()
        (root / 'data' / 'processed').mkdir(parents=True)
        shutil.copy2(INDEXER, root / 'src' / 'indexing.py')
        print('\nFASE A | Indice temporal con dos peliculas', flush=True)
        hash_a = write_catalog(root, [a,b]); first = index(root); before = inspect(root, first['collection'])
        checks.append(require(first['catalog_sha256'] == hash_a and before['count'] == first['chunks'] and qids(before) == {a['movie_id'], b['movie_id']}, 'Indice inicial consistente y legible tras reabrir Chroma'))
        print('\nFASE B | Modificar A, retirar B y agregar C', flush=True)
        hash_b = write_catalog(root, [updated,c]); second = index(root); after = inspect(root, second['collection'])
        checks.append(require(second['collection'] != first['collection'] and second['catalog_sha256'] == hash_b, 'El manifiesto selecciona una nueva version del indice'))
        checks.append(require(after['count'] == second['chunks'] and qids(after) == {a['movie_id'],c['movie_id']}, 'Alta y baja correctas en la coleccion activa'))
        old_ids = {r['id'] for r in before['rows'] if r['meta']['movie_id'] == a['movie_id']}
        new_rows = [r for r in after['rows'] if r['meta']['movie_id'] == a['movie_id']]
        checks.append(require(bool(new_rows) and all(r['meta']['content_hash']==new_hash for r in new_rows) and not old_ids.intersection(r['id'] for r in new_rows), 'Los fragmentos modificados reemplazan los IDs antiguos en el indice activo'))
        old = inspect(root, first['collection'])
        checks.append(require(old == before or ({r['id'] for r in old['rows']} == {r['id'] for r in before['rows']} and old['count'] == before['count']), 'Coleccion anterior retenida para respaldo; no se borra fisicamente'))
    checks.append(require(CATALOG.read_bytes()==raw and active_manifest.read_bytes()==manifest_before, 'Catalogo y manifiesto de produccion intactos'))
    report = {'fecha_utc': datetime.now(timezone.utc).isoformat(), 'tipo': 'prueba aislada de mantenimiento con cambio sintetico', 'catalogo_produccion_sha256': sha(raw), 'peliculas': {'modificada': a['title'], 'retirada': b['title'], 'agregada': c['title']}, 'indice_inicial': first, 'indice_actualizado': second, 'comprobaciones': checks, 'resultado': 'cumple', 'limitacion': 'Prueba con dos peliculas por version; no valida actualizacion de fuentes remotas ni escalabilidad. Colecciones antiguas quedan retenidas.'}
    OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'\nResultado: {OUT}', flush=True)

if __name__ == '__main__':
    main()
