"""Amplía CineGurú sin modificar el catálogo activo hasta publicar explícitamente."""
import argparse
from collections import Counter, deque
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import requests
import ingestion as ing

ACTIVE = ing.OUT
STAGE = ACTIVE / 'expansion'
FILES = ('movies.json', 'pilot_summary.csv', 'ingestion_errors.json', 'index_manifest.json')
# Prioridad editorial: más géneros y películas útiles para consultas de demostración.
SEEDS = [(t, int(y)) for line in '''The Shawshank Redemption|1994
The Godfather|1972
The Godfather Part II|1974
Pulp Fiction|1994
Forrest Gump|1994
Titanic (1997 film)|1997
The Lion King|1994
Toy Story|1995
Spirited Away|2001
Finding Nemo|2003
WALL-E|2008
Up (2009 film)|2009
Coco (2017 film)|2017
Inside Out (2015 film)|2015
Inside Out 2|2024
Spider-Man: Into the Spider-Verse|2018
Spider-Man: Across the Spider-Verse|2023
The Dark Knight|2008
Parasite (2019 film)|2019
Whiplash (2014 film)|2014
La La Land|2016
The Notebook|2004
Before Sunrise|1995
Pride & Prejudice (2005 film)|2005
The Grand Budapest Hotel|2014
The Social Network|2010
The Imitation Game|2014
The Pursuit of Happyness|2006
The Intouchables|2011
The Secret in Their Eyes|2009
A Fantastic Woman|2017
No (2012 film)|2012
Machuca|2004
Groundhog Day (film)|1993
Source Code (film)|2011
Predestination (film)|2014
About Time (2013 film)|2013
The Butterfly Effect|2004
Timecrimes|2007
The Adjustment Bureau|2011
Minority Report (film)|2002
Dark City (1998 film)|1998
The Thirteenth Floor|1999
Ghost in the Shell (1995 film)|1995
Ex Machina (film)|2014
Her (2013 film)|2013
Ready Player One (film)|2018
Free Guy|2021
The Batman (film)|2022
Top Gun: Maverick|2022
Barbie (film)|2023
Poor Things (film)|2023
Past Lives (film)|2023
Anatomy of a Fall|2023
The Zone of Interest (film)|2023
The Wild Robot|2024
Anora|2024
A Real Pain|2024
The Substance (film)|2024
Alien: Romulus|2024
Flow (2024 film)|2024
The Brutalist|2024
Mission: Impossible – The Final Reckoning|2025
Superman (2025 film)|2025
F1 (film)|2025
28 Years Later|2025
Shrek|2001
Ratatouille (film)|2007
Monsters, Inc.|2001
The Incredibles|2004
How to Train Your Dragon (2010 film)|2010
Klaus (film)|2019
Soul (2020 film)|2020
Luca (2021 film)|2021
Turning Red|2022
Puss in Boots: The Last Wish|2022
Suzume|2022
The Boy and the Heron|2023
'''.splitlines() for t,y in [line.rsplit('|',1)]]
YEARS = [1975, 1985, 1995, 2005, 2010, 2015, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025, 2026]


def load(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    temp.replace(path)


FILM = 'Q11424'


def valid_movie(m):
    if not (m.get('narrative') or {}).get('plot'):
        return False
    types = m.get('instance_ids', [])
    if FILM in types:
        return True
    # La ruta P279 comprobada durante la ingesta se conserva para publicar sin red.
    proof = m.get('film_type_proof') or {}
    path = proof.get('path', [])
    return bool(proof.get('property') == 'P279' and isinstance(path, list)
                and 2 <= len(path) <= 6 and path[0] in types and path[-1] == FILM
                and len(set(path)) == len(path))


class FilmTypes:
    """Comprueba P31/P279*, con caché y límites para respetar las APIs."""
    def __init__(self, api):
        self.api = api
        self.parents = {}

    def path(self, types):
        if FILM in types:
            return [FILM]
        pending = deque([x] for x in dict.fromkeys(types))
        seen = set()
        while pending and len(seen) < 100:
            path = pending.popleft()
            node = path[-1]
            if node == FILM:
                return path
            if node in seen or len(path) >= 6:
                continue
            seen.add(node)
            if node not in self.parents:
                entity = self.api.entities([node], 'claims').get(node, {})
                self.parents[node] = list(dict.fromkeys(
                    v['id'] for claim in entity.get('claims', {}).get('P279', [])
                    if claim.get('rank') != 'deprecated'
                    for v in [claim.get('mainsnak', {}).get('datavalue', {}).get('value', {})]
                    if isinstance(v, dict) and 'id' in v))
            for parent in self.parents[node]:
                if parent not in path:
                    if parent == FILM:
                        return path + [parent]
                    pending.append(path + [parent])
        return None

    def validate(self, m):
        if not (m.get('narrative') or {}).get('plot'):
            raise ValueError('Sin argumento válido en Wikipedia ni CMU')
        if valid_movie(m):
            return
        path = self.path(m.get('instance_ids', []))
        if not path:
            raise ValueError(f'No se pudo verificar P31/P279 hacia película: {m.get("instance_ids", [])}')
        m['film_type_proof'] = {'property': 'P279', 'path': path,
            'source_url': f'https://www.wikidata.org/wiki/{path[0]}#P279',
            'retrieved_at': ing.now()}
        if not valid_movie(m):
            raise ValueError('Ruta de tipo cinematográfico inválida')


def candidates(api, year):
    pages, cont = [], {}
    while True:
        result = api.get(ing.wiki('en'), action='query', list='categorymembers',
                         cmtitle=f'Category:{year} films', cmnamespace=0,
                         cmtype='page', cmlimit=500, cmprop='title', **cont)
        pages.extend(x['title'] for x in result.get('query', {}).get('categorymembers', []))
        cont = result.get('continue', {})
        if not cont:
            break
    pages = sorted(set(pages))
    random.Random(year).shuffle(pages)
    return [(p, year) for p in pages]


def queue(api, years):
    # Selección editorial primero, luego alternancia de años para no depender del alfabeto.
    yield from SEEDS
    groups = [deque(candidates(api, y)) for y in years]
    while any(groups):
        for group in groups:
            if group:
                yield group.popleft()


def write_stage(records, errors):
    previous = ing.OUT
    try:
        ing.OUT = STAGE
        ing.write_results(records, errors)
    finally:
        ing.OUT = previous


def publish():
    staged = STAGE / 'movies.json'
    if not staged.exists():
        raise SystemExit('No existe una ampliación preparada.')
    rows = load(staged)
    original = load(ACTIVE / 'movies.json')
    if len({m['movie_id'] for m in rows}) != len(rows) or not all(valid_movie(m) for m in rows):
        raise SystemExit('Ampliación inválida; catálogo activo intacto.')
    by_id = {m['movie_id']: m for m in rows}
    if any(by_id.get(m['movie_id']) != m for m in original):
        raise SystemExit('El catálogo activo cambió desde la preparación. No se publicará sobre datos distintos.')
    if len(rows) <= len(original):
        raise SystemExit('No hay películas nuevas para publicar.')
    backup = ACTIVE / ('backup_' + datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
    backup.mkdir()
    for name in FILES:
        if (ACTIVE / name).exists():
            shutil.copy2(ACTIVE / name, backup / name)
    for name in FILES[:3]:
        if (STAGE / name).exists():
            temp = ACTIVE / (name + '.tmp')
            shutil.copy2(STAGE / name, temp)
            temp.replace(ACTIVE / name)
    print(f'Publicado: {len(rows)} películas. Respaldo anterior: {backup}')
    print('Ahora ejecuta python src/indexing.py antes de iniciar Streamlit.')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--objetivo', type=int, default=100)
    p.add_argument('--cmu', type=Path, default=ing.ROOT / 'MovieSummaries.tar.gz')
    p.add_argument('--publicar', action='store_true')
    p.add_argument('--reintentar', action='store_true', help='Reintenta candidatos fallidos anteriormente')
    a = p.parse_args()
    if a.publicar:
        publish(); return
    if a.objetivo < 1:
        p.error('Objetivo inválido')
    active = load(ACTIVE / 'movies.json')
    original = {m['movie_id']: m for m in active}
    records = {m['movie_id']: m for m in load(STAGE/'movies.json')} if (STAGE/'movies.json').exists() else dict(original)
    # Conserva reparaciones y registros activos si hubo cambios desde la preparación.
    records.update(original)
    if not all(valid_movie(m) for m in records.values()):
        raise SystemExit('Hay registros no válidos en la base; se requiere revisión.')
    errors = load(STAGE/'ingestion_errors.json') if (STAGE/'ingestion_errors.json').exists() else []
    tried = set() if a.reintentar else {(e['title'], e['year']) for e in errors}
    known = {(ing.normalized(t), m['release_year']) for m in records.values() for t in m.get('aliases', []) + [m['title']]}
    if len(records) >= a.objetivo:
        write_stage(records, errors)
        print(f'Objetivo ya alcanzado: {len(records)} películas preparadas.'); return
    if not a.cmu.is_file():
        p.error(f'No existe el corpus CMU: {a.cmu}')
    contact = os.environ.get('CINEGURU_CONTACT') or input('Contacto Wikimedia (correo o URL de perfil): ').strip()
    if not contact or ('@' not in contact and not contact.startswith('https://')):
        p.error('Contacto no válido')
    api = ing.API(contact)
    cmu = ing.load_cmu(a.cmu)
    film_types = FilmTypes(api)
    print(f'Catálogo inicial: {len(records)}; objetivo: {a.objetivo}. El índice activo no se modificará.', flush=True)
    try:
        for title, year in queue(api, [y for y in YEARS if y <= ing.date.today().year]):
            if len(records) >= a.objetivo: break
            if (title,year) in tried or (ing.normalized(title),year) in known: continue
            try:
                m = ing.get_movie(api, title, year, cmu)
                film_types.validate(m)
                if m['movie_id'] in records:
                    known.add((ing.normalized(title),year)); continue
                records[m['movie_id']] = m
                errors = [e for e in errors if (e['title'], e['year']) != (title, year)]
                known.update((ing.normalized(t),year) for t in m.get('aliases',[]) + [title,m['title']])
                print(f'[{len(records)}/{a.objetivo}] {m["title"]} ({year}) | {m["narrative"]["source"]}', flush=True)
            except Exception as e:
                errors.append({'title':title,'year':year,'error':str(e)})
                tried.add((title,year))
                print(f'OMITIDA {title}: {e}', flush=True)
                if isinstance(e, requests.HTTPError) and e.response is not None and e.response.status_code in (429,503):
                    break
            write_stage(records, errors)
            if len(records) >= a.objetivo: break
    except KeyboardInterrupt:
        print('\nPausa solicitada. Se conserva lo obtenido.')
    finally:
        write_stage(records, errors)
        print(f'Preparadas: {len(records)} | Nuevas: {len(records)-len(original)} | Incidencias acumuladas: {len(errors)}')
        print('Narrativas:', dict(Counter(m['narrative']['source'] for m in records.values())))
        print('CMU:', sum(bool(m.get('cmu_match')) for m in records.values()))
        print('Commons candidatos:', sum(bool(m.get('image_candidate')) for m in records.values()))
        print(f'Catálogo preparado en {STAGE}. Aún no publicado.')


if __name__ == '__main__':
    main()
