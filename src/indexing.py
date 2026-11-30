"""CineGurú: segmentación, embeddings e índice local del catálogo piloto."""
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import argparse
import hashlib
import json
import re
import time

ROOT = Path(__file__).resolve().parent.parent if Path(__file__).parent.name == 'src' else Path(__file__).resolve().parent
DATA = ROOT / 'data' / 'processed'
MODEL_NAME = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
DB = ROOT / 'chroma_db'
MAX_TOTAL = 120
OVERLAP = 24
BATCH = 32
SCHEMA_VERSION = 1


def chunks(text, tokenizer, max_total, overlap):
    """Devuelve fragmentos del texto original sin truncar su representación."""
    if not getattr(tokenizer, 'is_fast', False):
        raise ValueError('Se necesita el tokenizador rápido del modelo para conservar offsets.')
    budget = max_total - tokenizer.num_special_tokens_to_add(pair=False)
    if not 0 <= overlap < budget:
        raise ValueError('Solapamiento inválido para el presupuesto de tokens.')
    offsets = tokenizer(text, add_special_tokens=False, truncation=False,
                        return_offsets_mapping=True, verbose=False)['offset_mapping']
    offsets = [(a, b) for a, b in offsets if b > a]
    start = 0
    while start < len(offsets):
        end = min(start + budget, len(offsets))
        while end > start:
            left, right = offsets[start][0], offsets[end-1][1]
            fragment = text[left:right]
            n = len(tokenizer(fragment, add_special_tokens=True, truncation=False,
                              verbose=False)['input_ids'])
            if n <= max_total:
                break
            end -= 1
        if end <= start:
            raise ValueError('No fue posible segmentar sin truncar.')
        yield fragment, n, left, right
        if end == len(offsets):
            break
        start = max(start + 1, end - overlap)


def labels(items):
    return [str(x.get('es') or x.get('en') or x.get('mul') or x.get('id')) for x in (items or []) if isinstance(x, dict) and (x.get('es') or x.get('en') or x.get('mul') or x.get('id'))]


def prepare(records, tokenizer, max_total, overlap):
    rows, seen = [], set()
    for record in records:
        qid = record['movie_id']
        if not re.fullmatch(r'Q[1-9]\d*', qid) or qid in seen:
            raise ValueError(f'QID inválido o repetido: {qid}')
        seen.add(qid)
        doc = record.get('narrative') or {}
        text = doc.get('plot', '')
        if not text.strip():
            continue
        if not doc.get('source_url') or not doc.get('license') or not doc.get('source'):
            raise ValueError(f'Falta procedencia o licencia en {qid}')
        digest = hashlib.sha256(text.encode('utf-8')).hexdigest()
        if doc.get('content_hash') and doc['content_hash'] != digest:
            raise ValueError(f'Hash del argumento no coincide: {qid}')
        for i, (fragment, n, left, right) in enumerate(chunks(text, tokenizer, max_total, overlap)):
            # Chroma guarda metadatos escalares; el catálogo conserva listas originales.
            meta = {'movie_id': qid, 'title': str(record['title']), 'year': int(record['release_year']),
                    'genres': ' | '.join(labels(record.get('genres'))),
                    'genre_ids': '|'.join(str(x['id']) for x in record.get('genres', []) if x.get('id')),
                    'source': str(doc['source']), 'language': str(doc.get('language') or 'und'),
                    'source_url': str(doc['source_url']), 'license': str(doc['license']),
                    'license_url': str(doc.get('license_url') or ''),
                    'attribution': str(doc.get('attribution') or ''),
                    'revision_id': str(doc.get('revision_id') or ''),
                    'page_id': str(doc.get('page_id') or ''),
                    'content_hash': digest, 'chunk_number': i, 'token_count': n,
                    'char_start': left, 'char_end': right}
            rows.append((f'{qid}-{digest[:16]}-{i:04d}', fragment, meta))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--consulta', default='viajes en el tiempo', help='Consulta de prueba semántica')
    args = parser.parse_args()
    path = DATA / 'movies.json'
    if not path.exists():
        raise SystemExit(f'No existe {path}. Ejecuta primero ingestion.py.')
    raw = path.read_bytes()
    catalog_hash = hashlib.sha256(raw).hexdigest()
    records = json.loads(raw.decode('utf-8-sig'))
    if not isinstance(records, list) or not records:
        raise SystemExit('Catálogo vacío o inválido.')
    start = time.perf_counter()
    import chromadb
    from sentence_transformers import SentenceTransformer
    print(f'Cargando {MODEL_NAME} en CPU (la primera vez se descarga)...', flush=True)
    model = SentenceTransformer(MODEL_NAME, device='cpu', token=False)
    max_total = min(MAX_TOTAL, int(model.max_seq_length))
    if max_total <= OVERLAP + model.tokenizer.num_special_tokens_to_add(pair=False):
        raise SystemExit('Longitud del modelo incompatible con el solapamiento.')
    rows = prepare(records, model.tokenizer, max_total, OVERLAP)
    if not rows:
        raise SystemExit('No existen argumentos indexables.')
    # Mitigación temporal para el fallo de persistencia HNSW de Chroma 1.5.9.
    # Mantener el umbral por encima del total de vectores de esta colección.
    sync_threshold = max(100000, len(rows) + 1)
    print(f'Fragmentos preparados: {len(rows)} | sync_threshold HNSW: {sync_threshold}', flush=True)
    config = {'hnsw_sync_threshold': sync_threshold, 'schema_version': SCHEMA_VERSION, 'model': MODEL_NAME, 'max_total_tokens': max_total,
              'overlap': OVERLAP, 'normalized_embeddings': True, 'distance': 'cosine',
              'dimension': int(model.get_embedding_dimension() if hasattr(model, 'get_embedding_dimension') else model.get_sentence_embedding_dimension()), 'catalog_sha256': catalog_hash}
    key = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()[:20]
    name = f'cineguru-{key}'
    client = chromadb.PersistentClient(path=str(DB))
    collection = client.get_or_create_collection(name=name, embedding_function=None,
                                                configuration={'hnsw': {'space': 'cosine', 'sync_threshold': sync_threshold}})
    # Una versión nueva no sustituye el manifiesto anterior hasta terminar.
    if collection.count() != len(rows):
        for offset in range(0, len(rows), BATCH):
            batch = rows[offset:offset+BATCH]
            texts = [r[1] for r in batch]
            vectors = model.encode(texts, batch_size=BATCH, normalize_embeddings=True,
                                   convert_to_numpy=True, show_progress_bar=False)
            if vectors.shape != (len(batch), config['dimension']):
                raise ValueError(f'Dimensión inesperada: {vectors.shape}')
            collection.upsert(ids=[r[0] for r in batch], documents=texts,
                              metadatas=[r[2] for r in batch], embeddings=vectors.tolist())
            print(f'Indexados {min(offset+BATCH,len(rows))}/{len(rows)} fragmentos', flush=True)
    if collection.count() != len(rows):
        raise RuntimeError('Conteo de Chroma inconsistente; manifiesto no publicado.')
    query = args.consulta.strip()
    if not query:
        raise SystemExit('La consulta de prueba no puede estar vacía.')
    q = model.encode([query], normalize_embeddings=True, convert_to_numpy=True)
    results = collection.query(query_embeddings=q.tolist(), n_results=min(30, len(rows)),
                               include=['documents', 'metadatas', 'distances'])
    if not results['ids'][0]:
        raise RuntimeError('La prueba de recuperación no devolvió fragmentos.')
    # Publicación atómica del puntero al índice completo.
    counts = Counter(r[2]['movie_id'] for r in rows)
    manifest = {**config, 'collection': name, 'indexed_at': datetime.now(timezone.utc).isoformat(),
                'catalog_records': len(records), 'indexed_movies': len(counts), 'chunks': len(rows),
                'languages': dict(Counter(r[2]['language'] for r in rows)),
                'sources': dict(Counter(r[2]['source'] for r in rows)),
                'max_observed_tokens': max(r[2]['token_count'] for r in rows),
                'seconds': round(time.perf_counter()-start, 2)}
    manifest_path = DATA / 'index_manifest.json'
    tmp = manifest_path.with_suffix('.tmp')
    tmp.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
    tmp.replace(manifest_path)
    print('\n=== ÍNDICE CINeGURÚ ==='.upper())
    print(f'Películas indexadas: {len(counts)} / {len(records)}')
    print(f'Fragmentos: {len(rows)} | Chroma: {collection.count()}')
    print(f'Dimensión: {config["dimension"]} | Máximo observado: {manifest["max_observed_tokens"]} tokens')
    print(f'Idiomas (fragmentos): {manifest["languages"]}')
    print(f'Fuentes (fragmentos): {manifest["sources"]}')
    print(f'Tiempo total de ejecución: {manifest["seconds"]} s')
    print(f'Manifiesto: {manifest_path}')
    print(f'\nConsulta de prueba: {query} (sin LLM ni umbral de relevancia)')
    used = set()
    for meta, distance in zip(results['metadatas'][0], results['distances'][0]):
        if meta['movie_id'] in used:
            continue
        used.add(meta['movie_id'])
        print(f'{len(used)}. {meta["title"]} ({meta["year"]}) | {meta["movie_id"]} | distancia coseno: {distance:.4f}')
        if len(used) == 5:
            break


if __name__ == '__main__':
    main()
