"""CineGurú: consultas factuales, filtros y generación contextualizada."""
import argparse
import re
from retrieval import Retriever, parse_filters, labels, named_labels, norm, metadata_only, display_title, is_time_query, time_genre, TIME_MOTIF, reference_sample, shared_specific_genres, requested_limit
from generation import generate
from descriptions import add_descriptions
from conversation import chat_turn


def result(message, items=None): return {'message':message,'items':items or []}


def metadata_item(m,reason):
    return {'movie':m,'reason':reason,'distance':None,'evidence':[], 'metadata_url':m.get('metadata_url') or 'https://www.wikidata.org/wiki/'+m['movie_id']}


def documentary_candidates(hits, reference=None, time_theme=False, limit=5):
    """Alternativa explícita: no presenta una explicación del LLM como verificada."""
    out=[]
    for h in hits:
        m=h['movie']; evidence=h['evidence']
        if not evidence: continue
        meta_url=None
        if time_theme:
            if time_genre(m):
                reason='El catálogo registra un género relacionado con viajes en el tiempo. Coincidencia documental; sin explicación narrativa validada.'
                meta_url=m.get('metadata_url') or 'https://www.wikidata.org/wiki/'+m['movie_id']+'#P136'
            elif any(TIME_MOTIF.search(norm(e['text'])) for e in evidence):
                reason='El fragmento recuperado menciona viajes temporales o un motivo relacionado. Candidata para revisar; no se confirmó una justificación narrativa.'
            else: continue
        elif reference:
            shared=shared_specific_genres(reference,m)
            reason='Coincidencia semántica con '+display_title(reference)+'.'
            motifs=h.get('shared_motifs',[])
            if motifs: reason+=' Motivos detectados en ambos argumentos: '+', '.join(motifs)+'.'
            if shared:
                reason+=' Géneros específicos compartidos según Wikidata: '+', '.join(shared)+'.'
                meta_url=m.get('metadata_url')
            reason+=' No se confirmó una comparación narrativa.'
        else: continue
        out.append({'movie':m,'reason':reason,'distance':h['distance'],'evidence':evidence,'metadata_url':meta_url,'status':'candidate','reference_evidence':h.get('motif_reference_evidence',[])})
        if len(out)>=limit: break
    return out


def ask(engine, question, threshold=.65, spoilers=False):
    q=question.strip()
    if not q: return result('Escribe una consulta.')
    clean=q.strip(' ¿?¡!.')
    ref=re.search(r'(?:parecidas?|similares?|semejantes?)\s+a\s+(.+?)(?:,|\s+(?:de los años|entre|desde|que no sean|sin terror)\b|$)',clean,re.I)
    factual=re.search(r'(qui[eé]n(?:es)?\s+dirigi[oó]|qui[eé]n\s+es\s+el\s+director\s+de|director\s+de|de\s+qu[eé]\s+trata|cu[aá]l\s+es\s+el\s+argumento\s+de|(?:cu[aá]l\s+es\s+el\s+)?g[eé]nero\s+de|en\s+qu[eé]\s+a[nñ]o\s+se\s+estren[oó]|a[nñ]o\s+de\s+estreno\s+de)\s+(.+)$',clean,re.I)
    reference=None
    if ref or factual:
        title=(ref[1] if ref else factual[2]).strip(' ¿?"“”')
        candidates=engine.resolve(title)
        if len(candidates)!=1:
            return result('No encontré esa película en el catálogo.' if not candidates else 'Título ambiguo: indica el año. '+', '.join(f"{display_title(m)} ({m['release_year']})" for m in candidates))
        reference=candidates[0]
    if factual and reference:
        m=reference; intent=norm(factual[1]); title=display_title(m)
        if 'dirigi' in intent or 'director' in intent:
            directors=named_labels(m.get('directors'))
            text=f"Director de {title} ({m['release_year']}): "+(', '.join(directors) if directors else 'Dato no disponible en el catálogo local; revisar el campo directors de movies.json.')
        elif 'genero' in intent:
            genres=named_labels(m.get('genres'))
            text=f"Géneros de {title}: "+(', '.join(genres) if genres else 'Dato no disponible.')
        elif 'ano' in intent: text=f"{title} se estrenó en {m['release_year']}."
        else: text=None
        if text:
            source = (m.get('director_provenance') or {}).get('source_url') if ('dirigi' in intent or 'director' in intent) else None
            return {**result(text+'\nFuente: '+(source or m.get('metadata_url') or 'https://www.wikidata.org/wiki/'+m['movie_id'])), 'reference_id':m['movie_id']}
    # No interpretar el año o género que forma parte del título de referencia como filtro.
    filters=parse_filters((clean[:ref.start(1)]+clean[ref.end(1):]) if ref else (q if not factual else ''))
    if filters['low'] is not None and filters['high'] is not None and filters['low']>filters['high']:
        return result('El intervalo de años es inválido.')
    if not (ref or factual) and metadata_only(q,filters):
        limit=requested_limit(q)
        movies=engine.metadata_search(filters,limit=limit)
        if not movies: return result('No encontré películas que cumplan esos filtros en el catálogo local.')
        diagnostics={'recuperados':len(movies),'cantidad_solicitada':limit,'modo':'filtros_metadatos'}
        items=add_descriptions(engine,[metadata_item(m,'Coincide con los criterios de género y año solicitados.') for m in movies],spoilers,diagnostics)
        return {**result('Películas que cumplen los filtros registrados en Wikidata:',items),'diagnostics':diagnostics}
    hits=engine.search(q,filters=filters,reference=reference['movie_id'] if ref else None,only=reference['movie_id'] if factual else None,threshold=threshold,limit=1 if factual else 6)
    if not hits: return {**result('No encontré evidencia suficiente en el catálogo para responder con esas restricciones.'), **({'reference_id':reference['movie_id']} if reference else {})}
    if factual or ref:
        diagnostics={'recuperados':len(hits)}
        if factual:
            m=reference
            items=[{'movie':m,'reason':'','evidence':[], 'distance':None,'status':'description'}]
            message='Sinopsis generada a partir del argumento del catálogo:'
        else:
            items=documentary_candidates(hits,reference,limit=5)
            for item in items:
                item['reason']=item['reason'].replace(' No se confirmó una comparación narrativa.','')
            message='Películas relacionadas por similitud semántica y señales temáticas:' if items else 'No encontré coincidencias documentales.'
        add_descriptions(engine,items,spoilers,diagnostics)
        if factual and not items[0].get('synopsis'):
            items[0]['status']='source_only';items[0]['evidence']=hits[0]['evidence'][:1]
            message='Película identificada; Ollama no produjo una sinopsis utilizable. Consulta las fuentes o el extracto inicial disponible.'
        return {**result(message,items),'diagnostics':diagnostics,'reference_id':reference['movie_id']}
    refdocs=reference_sample(engine.documents(reference['movie_id'])) if ref else None
    diagnostics={'recuperados':len(hits),'propuestos_llm':0,'citas_validas':0,'aprobados_juez':0}
    items=generate(q,hits,spoilers=spoilers,reference=reference['title'] if ref else None,reference_evidence=refdocs,mode='plot' if factual else 'recommend',diagnostics=diagnostics)
    for item in items: item['status']='auto_reviewed'
    if ref or (not factual and is_time_query(q)):
        used={i['movie']['movie_id'] for i in items}
        candidates=documentary_candidates([h for h in hits if h['movie']['movie_id'] not in used],reference if ref else None,is_time_query(q) and not ref,limit=max(0,5-len(items))) if len(items)<5 else []
        output=result('Resultados: explicaciones revisadas y coincidencias documentales identificadas por separado.' if items and candidates else 'Resultados con citas comprobadas y revisión automática (no garantiza exactitud):' if items else 'Coincidencias documentales para revisar; no se validó una explicación narrativa.' if candidates else 'No encontré evidencia suficiente para una respuesta fiable.',items+candidates)
    elif items:
        output=result('Resultados con citas comprobadas y revisión automática (no garantiza exactitud):',items)
    elif factual:
        m=reference; item=metadata_item(m,'No se pudo validar una sinopsis. Puedes consultar el documento narrativo original; puede contener spoilers.')
        item['evidence']=hits[0]['evidence'][:1]; item['status']='source_only'
        output=result('Película identificada, sin resumen validado:',[item])
    else: output=result('No encontré evidencia suficiente para una respuesta fiable.')
    if output['items']:
        add_descriptions(engine,output['items'],spoilers,diagnostics)
    output['diagnostics']=diagnostics
    if reference: output['reference_id']=reference['movie_id']
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--consulta'); parser.add_argument('--umbral',type=float,default=.65)
    parser.add_argument('--spoilers',action='store_true'); parser.add_argument('--diagnostico',action='store_true'); args=parser.parse_args()
    if not 0<=args.umbral<=2: parser.error('Umbral debe estar entre 0 y 2.')
    print('Cargando índice existente y modelo de embeddings...',flush=True)
    engine=Retriever()
    focus=None
    while True:
        try: q=args.consulta if args.consulta is not None else input('\nCineGurú > ')
        except (EOFError,KeyboardInterrupt): break
        if q.strip().lower() in ('salir','/bye'): break
        try:
            output,focus=chat_turn(engine,q,focus,args.umbral,args.spoilers)
            if output.get('interpreted_question'): print('Consulta interpretada:',output['interpreted_question'])
            print('\n'+output['message'])
            if args.diagnostico and output.get('diagnostics'): print('Diagnóstico:',output['diagnostics'])
            for i,item in enumerate(output['items'],1):
                m=item['movie']; d=item['distance']; suffix=f' | distancia {d:.4f}' if d is not None else ''
                print(f"\n{i}. {display_title(m)} ({m['release_year']}) | {m['movie_id']}{suffix}\n{item['reason']}")
                if item.get('synopsis'): print('Sinopsis generada a partir de fuentes: '+item['synopsis'])
                elif item.get('synopsis_excerpt'): print('Sinopsis no generada; extracto inicial disponible en las fuentes.' if not args.spoilers else 'Extracto inicial (idioma original): '+item['synopsis_excerpt'])
                elif item.get('synopsis_unavailable'): print('Sinopsis no disponible.')
                if item.get('status')=='candidate': print('Estado: coincidencia documental, no recomendación confirmada.')
                print('Géneros: '+', '.join(labels(m.get('genres'))))
                if item.get('metadata_url'): print('Fuente de metadatos: '+item['metadata_url']+' | CC0')
                for e in item['evidence']+item.get('reference_evidence',[])+item.get('synopsis_evidence',[]):
                    print(f"  Evidencia {e['id']} | {e['meta']['source']} | {e['meta']['source_url']}")
                    print(f"  Licencia: {e['meta']['license']} | Revisión: {e['meta'].get('revision_id','')}")
                    if args.spoilers: print('  Cita literal: '+e.get('quote',e['text']))
        except RuntimeError as e: print('Error: '+str(e))
        if args.consulta is not None: break

if __name__=='__main__': main()
