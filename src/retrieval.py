"""Recuperación local del índice CineGurú (compatible con indexing.py)."""
import hashlib
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent if Path(__file__).parent.name == 'src' else Path(__file__).resolve().parent
DATA = ROOT / 'data' / 'processed'
GENRES = {'ciencia ficcion': ('ciencia ficcion','science fiction','sci fi'),
          'terror': ('terror','horror'), 'suspenso': ('suspenso','suspense','thriller'),
          'accion': ('accion','action'), 'comedia': ('comedia','comedy'),
          'drama': ('drama',), 'romance': ('romance','romantic','romantica'),
          'aventura': ('aventura','adventure'), 'fantasia': ('fantasia','fantasy'),
          'animacion': ('animacion','animation','animated')}


def norm(s):
    s = ''.join(c for c in unicodedata.normalize('NFKD',str(s).lower()) if not unicodedata.combining(c))
    return ' '.join(re.findall(r'[a-z0-9]+',s))


def labels(items):
    return [str(x.get('es') or x.get('en') or x.get('mul') or x.get('fallback') or x.get('id') or '') if isinstance(x,dict) else str(x) for x in items or []]


def named_labels(items):
    return [x for x in labels(items) if x and not re.fullmatch(r'Q\d+', x)]


def display_title(record):
    return re.sub(r'\s*\((?:\d{4} )?(?:(?:American|British|French|Canadian|German|Spanish|Italian) )?film\)$', '', record['title'], flags=re.I)


def theme_query(question):
    q=norm(question)
    q=re.sub(r'\b(?:que no sean(?: de)?|sin|excepto|excluye|no sean de)\s+(?:peliculas de |el genero |de )?(?:'+'|'.join(re.escape(a) for v in GENRES.values() for a in v)+r')\b',' ',q)
    q=re.sub(r'\b(?:recomiendame|recomendar|recomienda|buscame|busca|dame|quiero|ver|peliculas?|filmes?|sobre|acerca de)\b',' ',q)
    return ' '.join(q.split())


# La cantidad es una instrucción de presentación, no un tema narrativo.
COUNT_WORDS = dict(zip(
    'una un uno dos tres cuatro cinco seis siete ocho nueve diez once doce trece catorce quince dieciseis diecisiete dieciocho diecinueve veinte'.split(),
    [1, 1, 1, *range(2, 21)]))
COUNT_PATTERN = re.compile(r'\b(' + '|'.join(COUNT_WORDS) + r'|\d{1,3})\s+(?=(?:peliculas?|filmes?|films?)\b)')


def requested_limit(question, default=5):
    match=COUNT_PATTERN.search(norm(question))
    if not match: return default
    word=match[1]
    count=int(word) if word.isdigit() else COUNT_WORDS[word]
    return max(1,min(20,count))


def metadata_only(question, filters):
    if not (filters['include'] or filters['exclude'] or filters['low'] is not None or filters['high'] is not None): return False
    q=theme_query(COUNT_PATTERN.sub('',norm(question)))
    for a in sorted({a for v in GENRES.values() for a in v},key=len,reverse=True):
        q=re.sub(r'\b'+re.escape(a)+r'\b',' ',q)
    q=re.sub(r'\b(?:19|20)\d{2}\b|\b\d{2}\b',' ',q)
    q=re.sub(r'\b(?:de|del|los|las|el|la|en|entre|desde|hasta|a|al|y|o|por|estrenadas?|estrenados?|estrenos?|ano|anos|decada|antes|despues|anteriores|posteriores|recientes|actuales|ultimos|genero|cine|que|sean)\b',' ',q)
    return not q.strip()


TIME_MOTIF=re.compile(r'\b(?:viaj\w* (?:en|a traves de) (?:el )?tiempo|viaj\w* (?:al pasado|al futuro)|maquina del tiempo|viaj\w* temporal\w*|bucle temporal|time travel\w*|time machine|time loop|travel\w* (?:back in|through) time|viaj\w* (?:hacia|en) (?:el )?(?:pasado|futuro)|viajar por el tiempo|viajes? temporales?|enviad\w* (?:desde el futuro|al pasado|al futuro)|(?:muev\w*|retroced\w*|viaj\w*) hacia atras en el tiempo|invert\w* (?:el tiempo|la entropia)|entropia (?:ha sido |fue )?invertida|atrapad\w* en un bucle|repet\w* (?:el mismo dia|el dia)|sent (?:back |forward )?in time)\b')



def is_time_query(question):
    return bool(re.search(r'\b(?:viajes? (?:en el tiempo|temporales?)|viajar en el tiempo)\b',norm(question)))


def time_genre(record):
    return any(TIME_MOTIF.search(norm(x)) for x in named_labels(record.get('genres')))


def reference_sample(documents, limit=12):
    """Muestreo distribuido, conservando orden narrativo y evitando solo el inicio."""
    if len(documents)<=limit: return documents
    return [documents[round(i*(len(documents)-1)/(limit-1))] for i in range(limit)]


def shared_specific_genres(a,b):
    """Géneros específicos compartidos según el catálogo, no equivalencia de tramas."""
    generic={'Q471839','Q2484376','Q188473','Q130232','Q319221','Q157443','Q200092','Q2431196','Q185867'}
    def by_id(m):
        return {g['id']:labels([g])[0] for g in m.get('genres',[]) if g.get('id') and g['id'] not in generic}
    aa,bb=by_id(a),by_id(b)
    return [aa[k] for k in sorted(aa.keys() & bb.keys()) if aa[k]]


def genre_set(record):
    names = [norm(x.get(k,'')) for x in record.get('genres',[]) for k in ('es','en','mul')]
    return {g for g, aliases in GENRES.items() if any(re.search(r'\b'+re.escape(a)+r'\b',n) for n in names for a in aliases)}


def parse_filters(question):
    q = norm(question)
    negative = set(); positive = set()
    for g, aliases in GENRES.items():
        for alias in aliases:
            if re.search(r'\b(?:sin|excepto|excluye|excluir|que no sean|que no sean de|no sean de|no de|nada de)\s+(?:peliculas de |el genero |de )?'+re.escape(alias)+r'\b',q):
                negative.add(g)
            elif re.search(r'\b'+re.escape(alias)+r'\b',q):
                positive.add(g)
    positive -= negative
    low=high=None
    m=re.search(r'\b(?:entre|desde|de)\s+(?:el\s+)?(?:ano\s+)?((?:19|20)\d{2})\s+(?:y|a|hasta|al)\s+(?:el\s+)?(?:ano\s+)?((?:19|20)\d{2})\b',q)
    if m: low,high=map(int,m.groups())
    else:
        m=re.search(r'\b(?:anos|decada de(?: los)?|decada del)\s+((?:19|20)?\d{2})\b',q)
        if m:
            low=int(m[1]); low=low+1900 if 30<=low<100 else low+2000 if low<30 else low; high=low+9
        else:
            m=re.search(r'\b(antes del?|despues del?|desde|hasta|anteriores al?|posteriores al?|en|del|de|el|ano|estrenadas?|estrenados?)\s+(?:el\s+)?(?:ano\s+)?((?:19|20)\d{2})\b',q)
            if m:
                y=int(m[2]); op=m[1]
                if op in ('antes de','antes del','anteriores a','anteriores al'): high=y-1
                elif op in ('despues de','despues del','posteriores a','posteriores al'): low=y+1
                elif op=='desde': low=y
                elif op=='hasta': high=y
                else: low=high=y
            elif re.search(r'\b(recientes|actuales|ultimos anos|estrenos recientes)\b',q): low=2020
    return {'include':positive,'exclude':negative,'low':low,'high':high}


def matches(record,filters):
    y=record['release_year']; gs=genre_set(record)
    if filters['low'] is not None and y<filters['low']: return False
    if filters['high'] is not None and y>filters['high']: return False
    if not filters['include'].issubset(gs): return False
    # No afirmar ausencia de terror si los géneros son desconocidos/no normalizados.
    if filters['exclude'] and (not gs or gs & filters['exclude']): return False
    return True


class Retriever:
    def __init__(self):
        import chromadb
        from sentence_transformers import SentenceTransformer
        self.manifest=json.loads((DATA/'index_manifest.json').read_text(encoding='utf-8'))
        raw=(DATA/'movies.json').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=self.manifest['catalog_sha256']:
            raise RuntimeError('Catálogo cambió: ejecuta python src/indexing.py antes de consultar.')
        self.records={r['movie_id']:r for r in json.loads(raw.decode('utf-8-sig'))}
        self.client=chromadb.PersistentClient(path=str(ROOT/'chroma_db'))
        self.collection=self.client.get_collection(self.manifest['collection'], embedding_function=None)
        if self.collection.count()!=self.manifest['chunks']:
            raise RuntimeError('Índice incompleto; vuelve a ejecutar indexing.py.')
        self.model=SentenceTransformer(self.manifest['model'], device='cpu', token=False)

    def resolve(self,title):
        n=norm(title); year=None
        m=re.search(r'\b((?:19|20)\d{2})$',n)
        if m: year=int(m[1]); n=n[:m.start()].strip()
        exact=[]
        for r in self.records.values():
            aliases=[r['title'],display_title(r),r.get('title_en',''),*r.get('aliases',[])]
            # Aceptar título sin el artículo inicial inglés, si no es ambiguo.
            names={norm(a) for a in aliases}; names|={a[4:] for a in names if a.startswith('the ')}
            if n in names and (year is None or r['release_year']==year): exact.append(r)
        return exact

    def documents(self,qid, embeddings=False):
        include=['documents','metadatas']+(['embeddings'] if embeddings else [])
        d=self.collection.get(where={'movie_id':qid},include=include)
        rows=[{'id':i,'text':t,'meta':m,'distance':None} for i,t,m in zip(d['ids'],d['documents'],d['metadatas'])]
        if embeddings:
            for row,v in zip(rows,d['embeddings']): row['vector']=v
        return sorted(rows,key=lambda r:r['meta'].get('chunk_number',0))

    def metadata_search(self,filters,limit=5):
        movies=[r for r in self.records.values() if matches(r,filters)]
        return sorted(movies,key=lambda r:(-r['release_year'],r['title']))[:limit]

    def search(self,question,filters=None,reference=None,limit=5,threshold=.65,only=None):
        import numpy as np
        filters=filters or parse_filters(question)
        allowed=[qid for qid,r in self.records.items() if r.get('narrative') and matches(r,filters) and qid!=reference and (only is None or qid==only)]
        if not allowed: return []
        if only:
            docs=self.documents(only)[:4]
            return [{'movie':self.records[only],'distance':None,'evidence':docs}] if docs else []
        refdocs=[]
        if reference:
            refdocs=reference_sample(self.documents(reference,embeddings=True))
            if not refdocs: return []
            sample=np.asarray([r['vector'] for r in refdocs],dtype=float)
            centroid=sample.mean(axis=0)
            centroid=centroid/max(float(np.linalg.norm(centroid)),1e-12)
            vec=[centroid.tolist()]+sample.tolist()
        else:
            vec=self.model.encode([theme_query(question) or question],normalize_embeddings=True,convert_to_numpy=True).tolist()
        result=self.collection.query(query_embeddings=vec,n_results=min(self.collection.count(),max(100,limit*25)),where={'movie_id':{'$in':allowed}},include=['documents','metadatas','distances'])
        groups={}
        for ids,docs,metas,distances in zip(result['ids'],result['documents'],result['metadatas'],result['distances']):
            for id_,text,meta,d in zip(ids,docs,metas,distances):
                d=float(d); qid=meta['movie_id']
                if qid not in allowed or d>threshold: continue
                h=groups.setdefault(qid,{'movie':self.records[qid],'distance':d,'evidence':[]})
                h['distance']=min(h['distance'],d)
                e=next((x for x in h['evidence'] if x['id']==id_),None)
                if e: e['distance']=min(e['distance'],d)
                else: h['evidence'].append({'id':id_,'text':text,'meta':meta,'distance':d})
        time_theme=not reference and is_time_query(question)
        if time_theme:
            # Un género temático explícito puede recuperar un registro aunque su
            # argumento no supere el umbral vectorial. No inventar una distancia.
            for qid in allowed:
                if qid not in groups:
                    docs=self.documents(qid)
                    explicit=[e for e in docs if TIME_MOTIF.search(norm(e['text']))]
                    if explicit:
                        groups[qid]={'movie':self.records[qid],'distance':None,'evidence':explicit[:2]}
        out=[]
        for qid,h in groups.items():
            evidence=sorted(h['evidence'],key=lambda e:e['distance'] if e['distance'] is not None else 2.0)
            if time_theme:
                explicit=[e for e in evidence if TIME_MOTIF.search(norm(e['text']))]
                if not explicit:
                    explicit=[e for e in self.documents(qid) if TIME_MOTIF.search(norm(e['text']))]
                if not explicit: continue
                evidence=explicit[:2]
            h['evidence']=evidence[:2]
            if reference:
                # Penalización pequeña por falta de géneros compartidos, no un filtro duro.
                rg=genre_set(self.records[reference]); cg=genre_set(h['movie'])
                specific=shared_specific_genres(self.records[reference],h['movie'])
                h['rank_score']=h['distance']+.08*(1-len(rg&cg)/max(1,len(rg|cg)))-min(.12,.05*len(specific))
            else: h['rank_score']=h['distance'] if h['distance'] is not None else 2.0
            out.append(h)
        if reference and out:
            from motifs import shared_motifs, matching_evidence
            ref_record=self.records[reference]
            ref_plot=(ref_record.get('narrative') or {}).get('plot','')
            # First shortlist uses the existing approximate neighbors and literal motifs.
            for h in out:
                plot=(h['movie'].get('narrative') or {}).get('plot','')
                h['shared_motifs']=shared_motifs(ref_plot,plot)
                h['rank_score']-=min(.12,.035*len(h['shared_motifs']))
            shortlist=sorted(out,key=lambda h:h['rank_score'])[:max(30,limit*5)]
            # Global centroid from the existing index; one batched read, no re-indexing.
            qids=[h['movie']['movie_id'] for h in shortlist]
            ref_all=self.documents(reference,embeddings=True)
            ref_center=np.mean([d['vector'] for d in ref_all],axis=0)
            ref_center=ref_center/max(float(np.linalg.norm(ref_center)),1e-12)
            raw=self.collection.get(where={'movie_id':{'$in':qids}},include=['embeddings','documents','metadatas'])
            by_movie={}
            for ident,text,meta,v in zip(raw['ids'],raw['documents'],raw['metadatas'],raw['embeddings']):
                by_movie.setdefault(meta['movie_id'],[]).append({'id':ident,'text':text,'meta':meta,'distance':None,'vector':v})
            for h in shortlist:
                docs=by_movie.get(h['movie']['movie_id'],[])
                if not docs: continue
                center=np.mean([d['vector'] for d in docs],axis=0)
                center=center/max(float(np.linalg.norm(center)),1e-12)
                global_distance=float(np.clip(1-np.dot(ref_center,center),0,2))
                h['global_distance']=global_distance
                # Keep local cosine as a diagnostic, not the only ranking feature.
                h['rank_score']+=.55*(global_distance-h['distance'])
                ev=matching_evidence(docs,h['shared_motifs'])
                refs=matching_evidence(ref_all,h['shared_motifs'])
                # Advertise only signals supported by the displayed indexed fragments on both sides.
                from motifs import present_motifs
                confirmed=set().union(*(present_motifs(e['text']) for e in ev)) & set().union(*(present_motifs(e['text']) for e in refs)) & set(h['shared_motifs'])
                h['shared_motifs']=sorted(confirmed)
                h['motif_reference_evidence']= [{k:v for k,v in e.items() if k!='vector'} for e in refs] if confirmed else []
                if confirmed:
                    clean=[{k:v for k,v in e.items() if k!='vector'} for e in ev]
                    h['evidence']=list({e['id']:e for e in clean+h['evidence']}.values())[:3]
            out=shortlist
        return sorted(out,key=lambda h:h['rank_score'])[:limit]
