"""CineGurú: piloto de ingesta. No crea embeddings ni llama al LLM."""
import argparse
import gzip
import hashlib
import io
import json
import os
import re
import tarfile
import time
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent if Path(__file__).parent.name == 'src' else Path(__file__).resolve().parent
OUT = ROOT / 'data' / 'processed'
WD = 'https://www.wikidata.org/w/api.php'
CM = 'https://commons.wikimedia.org/w/api.php'
CMU_URL = 'https://www.cs.cmu.edu/~ark/personas/'
# Títulos de artículos EN candidatos, con año esperado para desambiguar.
SEEDS = [
    ('Interstellar (film)', 2014), ('The Matrix', 1999),
    ('Back to the Future', 1985), ('Project Hail Mary (film)', 2026),
    ('Dune: Part Two', 2024), ('Tenet (film)', 2020),
    ('Arrival (film)', 2016), ('Contact (1997 American film)', 1997),
    ('Psycho (1960 film)', 1960), ('Metropolis (1927 film)', 1927),
    ('2001: A Space Odyssey (film)', 1968), ('Solaris (1972 film)', 1972),
    ('Alien (film)', 1979), ('Blade Runner', 1982), ('The Terminator', 1984),
    ('The Thing (1982 film)', 1982), ('Aliens (film)', 1986),
    ('12 Monkeys', 1995), ('The Truman Show', 1998), ('The Sixth Sense', 1999),
    ('Memento (film)', 2000), ('Donnie Darko', 2001),
    ('The Prestige (film)', 2006), ('Sunshine (2007 film)', 2007),
    ('Inception', 2010), ('Shutter Island (film)', 2010),
    ('Looper (film)', 2012), ('Gravity (2013 film)', 2013),
    ('Edge of Tomorrow', 2014), ('The Martian (film)', 2015),
    ('Blade Runner 2049', 2017), ('Ad Astra (film)', 2019),
    ('Palm Springs (2020 film)', 2020), ('Dune (2021 film)', 2021),
    ('Everything Everywhere All at Once', 2022), ('Nope (film)', 2022),
    ('Oppenheimer (film)', 2023), ('The Creator (2023 film)', 2023),
    ('Conclave (film)', 2024), ('Mickey 17', 2025), ('Sinners (2025 film)', 2025),
]


def now():
    return datetime.now(timezone.utc).isoformat()


def normalized(s):
    return ''.join(c for c in unicodedata.normalize('NFKD', s.casefold()) if not unicodedata.combining(c))


def wiki(lang):
    return f'https://{lang}.wikipedia.org/w/api.php'


class API:
    def __init__(self, contact):
        self.session = requests.Session()
        self.session.headers['User-Agent'] = f'CineGuru/0.2 (proyecto universitario; {contact}) requests/{requests.__version__}'
        self.labels_cache = {}

    def get(self, url, **params):
        params = {'format': 'json', 'formatversion': 2, 'maxlag': 5, **params}
        for attempt in range(3):
            time.sleep(0.65)
            try:
                r = self.session.get(url, params=params, timeout=40)
                if r.status_code in (429, 503, 502, 504):
                    retry = r.headers.get('Retry-After', '')
                    delay = int(retry) if retry.isdigit() else 5 * (attempt + 1)
                    if delay > 120 or attempt == 2:
                        r.raise_for_status()
                    time.sleep(delay)
                    continue
                r.raise_for_status()
                data = r.json()
                if 'error' in data:
                    code = data['error'].get('code')
                    if code in ('maxlag', 'ratelimited') and attempt < 2:
                        time.sleep(10 * (attempt + 1))
                        continue
                    raise RuntimeError(f'{code}: {data["error"].get("info")}')
                return data
            except (requests.Timeout, requests.ConnectionError):
                if attempt == 2:
                    raise
                time.sleep(3 * (attempt + 1))
        raise RuntimeError('API no disponible')

    def page(self, lang, title):
        data = self.get(wiki(lang), action='query', titles=title, redirects=1,
                        prop='pageprops|revisions', rvprop='ids|timestamp')
        pages = data['query']['pages']
        if isinstance(pages, dict):
            pages = list(pages.values())
        p = pages[0]
        if 'missing' in p or 'invalid' in p or 'disambiguation' in p.get('pageprops', {}):
            raise ValueError(f'Página no válida: {title}')
        return p

    def entities(self, ids, props):
        return self.get(WD, action='wbgetentities', ids='|'.join(ids), props=props,
                        languages='es|en').get('entities', {})

    def labels(self, ids):
        missing = list(dict.fromkeys(i for i in ids if i not in self.labels_cache))
        for start in range(0, len(missing), 40):
            for qid, e in self.get(WD, action='wbgetentities', ids='|'.join(missing[start:start+40]), props='labels', languages='es|en|mul').get('entities', {}).items():
                labels = e.get('labels', {})
                self.labels_cache[qid] = {lang: v['value'] for lang, v in labels.items()}
        return [{'id': i, 'es': self.labels_cache.get(i, {}).get('es', ''),
                 'en': self.labels_cache.get(i, {}).get('en', ''),
                 'mul': self.labels_cache.get(i, {}).get('mul', '')} for i in ids]


def values(e, prop):
    rows = [x for x in e.get('claims', {}).get(prop, []) if x.get('rank') != 'deprecated']
    preferred = [x for x in rows if x.get('rank') == 'preferred']
    if preferred:
        rows = preferred
    return [x['mainsnak']['datavalue']['value'] for x in rows if 'datavalue' in x.get('mainsnak', {})]


def ids(e, prop):
    return list(dict.fromkeys(v['id'] for v in values(e, prop) if isinstance(v, dict) and 'id' in v))


def extract_plot(html):
    soup = BeautifulSoup(html, 'html.parser')
    for el in soup.select('sup.reference, .mw-editsection, .hatnote, table, figure, .navbox, style, script, .reflist'):
        el.decompose()
    # Funciona tanto con encabezados h2 directos como con wrappers mw-heading.
    chosen = []
    names = {'plot', 'synopsis', 'story', 'argumento', 'sinopsis', 'trama', 'premise', 'premisa'}
    for h in soup.find_all(re.compile(r'^h[2-6]$')):
        label = normalized(h.get_text(' ', strip=True)).strip()
        if label not in names:
            continue
        level = int(h.name[1])
        paragraphs = []
        for tag in h.find_all_next(['p', 'h2', 'h3', 'h4', 'h5', 'h6']):
            if tag.name.startswith('h') and int(tag.name[1]) <= level:
                break
            if tag.name == 'p':
                text = ' '.join(tag.get_text(' ', strip=True).split())
                if text:
                    paragraphs.append(text)
        text = '\n\n'.join(paragraphs)
        if text:
            chosen.append((label, text))
    if not chosen:
        return '', ''
    # Una trama completa es preferible a una premisa breve.
    return max(chosen, key=lambda x: (x[0] not in ('premise', 'premisa'), len(x[1])))


def narrative(api, lang, page, qid):
    if page.get('pageprops', {}).get('wikibase_item') != qid:
        raise ValueError('El QID del artículo no coincide')
    rev = page['revisions'][0]['revid']
    result = api.get(wiki(lang), action='parse', oldid=rev, prop='text|revid', disableeditsection=1)['parse']
    raw = result['text']
    if isinstance(raw, dict):
        raw = raw['*']
    section, plot = extract_plot(raw)
    if not plot:
        return None
    article = f'https://{lang}.wikipedia.org/wiki/{quote(page["title"].replace(" ", "_"), safe="()_")}'
    return {'source': 'Wikipedia', 'language': lang, 'section': section, 'plot': plot,
            'page_id': page['pageid'], 'revision_id': rev,
            'source_url': f'https://{lang}.wikipedia.org/w/index.php?oldid={rev}',
            'article_url': article, 'license': 'CC BY-SA 4.0 (salvo excepciones)',
            'license_url': 'https://creativecommons.org/licenses/by-sa/4.0/',
            'attribution': f'Colaboradores de Wikipedia: {page["title"]}; consultar historial del artículo.',
            'retrieved_at': now(), 'content_hash': hashlib.sha256(plot.encode()).hexdigest()}


def load_cmu(path):
    if not path:
        return {}, {}
    def parse_rows(binary, name):
        if name.endswith('.gz'):
            binary = gzip.GzipFile(fileobj=binary)
        with io.TextIOWrapper(binary, encoding='utf-8') as f:
            for line in f:
                yield line.rstrip('\n').split('\t')
    output = []
    for base in ('movie.metadata.tsv', 'plot_summaries.txt'):
        rows = {}
        with tarfile.open(path, 'r:*') as archive:
            match = next((m for m in archive.getmembers() if m.isfile() and Path(m.name).name in (base, base+'.gz')), None)
            if match is None:
                raise ValueError(f'No se encontró {base} en el archivo CMU')
            with archive.extractfile(match) as binary:
                for row in parse_rows(binary, match.name):
                    if len(row) >= (4 if base.startswith('movie') else 2):
                        rows[row[0]] = row[1:4] if base.startswith('movie') else '\t'.join(row[1:])
        output.append(rows)
    return tuple(output)


def cmu_document(cmu, page_id, entity, year):
    meta, plots = cmu
    key = str(page_id)
    if key not in meta or key not in plots:
        return None
    freebase, title, release = meta[key]
    current_fb = values(entity, 'P646')
    # Se exige ID de página + año, y se descartan conflictos Freebase si consta.
    if release[:4] != str(year) or (current_fb and freebase not in current_fb):
        return None
    plot = plots[key].strip()
    if not plot:
        return None
    return {'source': 'CMU Movie Summary Corpus', 'language': 'en', 'section': 'plot summary', 'plot': plot,
            'page_id': page_id, 'revision_id': None, 'snapshot': '2012-11-02',
            'source_url': CMU_URL, 'article_url': f'https://en.wikipedia.org/?curid={page_id}',
            'license': 'CC BY-SA 3.0 US', 'license_url': 'https://creativecommons.org/licenses/by-sa/3.0/us/',
            'attribution': f'Bamman, O’Connor y Smith (2013); colaboradores de Wikipedia, {title}.',
            'retrieved_at': now(), 'content_hash': hashlib.sha256(plot.encode()).hexdigest()}


def image_candidate(api, entity):
    for prop, kind in [('P3383', 'cartel'), ('P18', 'imagen')]:
        for filename in values(entity, prop)[:1]:
            if not isinstance(filename, str):
                continue
            data = api.get(CM, action='query', titles='File:'+filename, prop='imageinfo',
                           iiprop='url|extmetadata|mime', iiurlwidth=300)
            pages = data['query']['pages']
            if isinstance(pages, dict):
                pages = list(pages.values())
            infos = pages[0].get('imageinfo', [])
            if not infos:
                continue
            info = infos[0]
            md = info.get('extmetadata', {})
            def value(k):
                value = md.get(k, {}).get('value', '')
                return BeautifulSoup(value, 'html.parser').get_text(' ', strip=True) if '<' in value else value.strip()
            return {'type': kind, 'filename': filename, 'file_page_url': info.get('descriptionurl'),
                    'thumbnail_url': info.get('thumburl'), 'license': value('LicenseShortName'),
                    'license_url': value('LicenseUrl'), 'artist': value('Artist'), 'credit': value('Credit'),
                    'restrictions': value('Restrictions'), 'review_status': 'pendiente_revision_manual',
                    'approved_for_display': False}
    return None


def get_movie(api, title, year, cmu):
    en = api.page('en', title)
    qid = en.get('pageprops', {}).get('wikibase_item')
    if not qid:
        raise ValueError('Artículo sin QID')
    entity = api.entities([qid], 'labels|aliases|claims|sitelinks').get(qid)
    if not entity:
        raise ValueError('Entidad no disponible')
    dates = [v['time'][1:11] for v in values(entity, 'P577') if isinstance(v, dict) and 'time' in v and v.get('precision', 0) >= 9 and v['time'].startswith('+')]
    if not any(d[:4] == str(year) for d in dates):
        raise ValueError(f'Año esperado {year} no coincide con fechas Wikidata {dates}')
    if year == date.today().year and not any(re.fullmatch(r'\d{4}-\d{2}-\d{2}', d) and d[5:7] != '00' and d[8:10] != '00' and d <= date.today().isoformat() for d in dates if d[:4] == str(year)):
        raise ValueError('No se encontró fecha de estreno pasada con precisión de día')
    if year > date.today().year:
        raise ValueError('Película futura')
    labels = entity.get('labels', {})
    es_title = labels.get('es', {}).get('value', '')
    en_title = labels.get('en', {}).get('value', en['title'])
    record = {'movie_id': qid, 'title': es_title or en_title, 'title_en': en_title,
              'aliases': sorted(set([en['title'], title, en_title, es_title] + [a['value'] for lang in ('es','en') for a in entity.get('aliases', {}).get(lang, [])]) - {''}),
              'release_year': year, 'release_dates': dates, 'instance_ids': ids(entity, 'P31'),
              'metadata_url': f'https://www.wikidata.org/wiki/{qid}', 'metadata_license': 'CC0',
              'metadata_revision': entity.get('lastrevid'), 'imdb_ids': values(entity, 'P345'), 'tmdb_ids': values(entity, 'P4947'),
              'wikipedia_en_page_id': en['pageid'], 'retrieved_at': now(), 'warnings': []}
    props = {'genres':'P136', 'directors':'P57', 'cast':'P161', 'original_languages':'P364'}
    all_ids = {name: ids(entity, prop) for name, prop in props.items()}
    # Recuperar reparto principal (máx. 8 para el piloto); género y dirección completos.
    all_ids['cast'] = all_ids['cast'][:8]
    api.labels([i for v in all_ids.values() for i in v])
    for name, v in all_ids.items():
        record[name] = api.labels(v)
    es_doc = en_doc = None
    es_page_title = entity.get('sitelinks', {}).get('eswiki', {}).get('title')
    if es_page_title:
        try:
            es_doc = narrative(api, 'es', api.page('es', es_page_title), qid)
        except Exception as exc:
            record['warnings'].append(f'Wikipedia ES: {exc}')
    # 80 palabras es un umbral operativo inicial, no una garantía de calidad.
    if not es_doc or len(es_doc['plot'].split()) < 80 or es_doc['section'] in ('premise','premisa'):
        try:
            en_doc = narrative(api, 'en', en, qid)
        except Exception as exc:
            record['warnings'].append(f'Wikipedia EN: {exc}')
    backup = cmu_document(cmu, en['pageid'], entity, year)
    candidates = [d for d in (es_doc, en_doc, backup) if d and len(d['plot'].split()) >= 80]
    selected = next((d for d in candidates if d['source'] == 'Wikipedia' and d['section'] not in ('premise','premisa')), None)
    if not selected and candidates:
        selected = max(candidates, key=lambda d: len(d['plot'].split()))
    record['narrative'] = selected
    record['cmu_match'] = backup is not None
    record['cmu_backup'] = backup if backup is not selected else None
    try:
        record['image_candidate'] = image_candidate(api, entity)
    except Exception as exc:
        record['image_candidate'] = None
        record['warnings'].append(f'Commons: {exc}')
    return record


def write_results(records, errors):
    OUT.mkdir(parents=True, exist_ok=True)
    for filename, value in [('movies.json', list(records.values())), ('ingestion_errors.json', errors)]:
        path = OUT / filename
        tmp = path.with_suffix('.tmp')
        tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
        tmp.replace(path)
    table = []
    for r in records.values():
        d = r.get('narrative') or {}
        table.append({'movie_id': r['movie_id'], 'title': r['title'], 'year': r['release_year'],
                      'source': d.get('source'), 'language': d.get('language'),
                      'words': len(d.get('plot', '').split()), 'cmu_match': r.get('cmu_match'),
                      'commons_candidate': bool(r.get('image_candidate')), 'warnings': ' | '.join(r.get('warnings', []))})
    pd.DataFrame(table, columns=['movie_id','title','year','source','language','words','cmu_match','commons_candidate','warnings']).to_csv(OUT/'pilot_summary.csv', index=False, encoding='utf-8-sig')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--limite', type=int, default=len(SEEDS), help='Cantidad de candidatos a consultar')
    parser.add_argument('--cmu', type=Path, help='Archivo original MovieSummaries.tar.gz (opcional)')
    parser.add_argument('--actualizar', action='store_true', help='Volver a consultar registros existentes')
    args = parser.parse_args()
    contact = os.environ.get('CINEGURU_CONTACT') or input('Contacto para Wikimedia (tu correo o URL de perfil Wikimedia): ').strip()
    if not contact or ('@' not in contact and not contact.startswith('https://')):
        parser.error('Indica un correo o una URL de contacto válida.')
    if args.limite < 1:
        parser.error('--limite debe ser positivo')
    api = API(contact)
    cmu = load_cmu(args.cmu)
    path = OUT / 'movies.json'
    records = {r['movie_id']: r for r in json.loads(path.read_text(encoding='utf-8'))} if path.exists() else {}
    errors = []
    for i, (title, year) in enumerate(SEEDS[:args.limite], 1):
        if not args.actualizar and not args.cmu and any(title in r.get('aliases', []) and year == r['release_year'] and r.get('narrative') for r in records.values()):
            print(f'[{i}] {title}: ya guardada', flush=True)
            continue
        try:
            movie = get_movie(api, title, year, cmu)
            records[movie['movie_id']] = movie
            d = movie['narrative'] or {}
            print(f'[{i}] {movie["title"]} ({year}) | {movie["movie_id"]} | {d.get("source", "sin argumento")} | {d.get("language", "-")}', flush=True)
        except Exception as exc:
            errors.append({'title': title, 'year': year, 'error': str(exc)})
            print(f'[{i}] OMITIDA {title}: {exc}', flush=True)
            if isinstance(exc, requests.HTTPError) and exc.response is not None and exc.response.status_code == 429:
                print('Límite de solicitudes: se detiene la ingesta; puedes reanudarla más tarde.')
                break
        write_results(records, errors)
    write_results(records, errors)
    valid = [r for r in records.values() if r.get('narrative')]
    print(f'\nCatálogo: {len(records)} | Con argumento: {len(valid)} | Errores de esta ejecución: {len(errors)}')
    print('Fuentes narrativas:', dict(pd.Series([r['narrative']['source'] for r in valid], dtype='object').value_counts()))
    print('Coincidencias CMU:', sum(bool(r.get('cmu_match')) for r in records.values()))
    print('Candidatos Commons (NO aprobados):', sum(bool(r.get('image_candidate')) for r in records.values()))
    print('Archivos:', OUT)
    if not valid:
        raise SystemExit('Sin argumentos válidos. Revisar errores antes de indexar.')


if __name__ == '__main__':
    main()
