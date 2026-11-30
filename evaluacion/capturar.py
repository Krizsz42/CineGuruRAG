"""Captura resultados reales del motor existente. No reindexa ni cambia sus archivos."""
import argparse, csv, json, sys, time, unicodedata, re
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'src'))

def norm(text):
    return ' '.join(re.findall(r'[a-z0-9]+',''.join(c for c in unicodedata.normalize('NFKD',str(text).lower()) if not unicodedata.combining(c))))

def save(path, rows):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf8');tmp.replace(path)

def doc(d):
    m=d.get('meta',{});return dict(id=d.get('id'),text=d.get('text',''),source=m.get('source'),source_url=m.get('source_url'),movie_id=m.get('movie_id'))

def check(case,output,focus):
    kind=case['kind'];items=output.get('items',[])
    if kind=='sinopsis':
        ok=len(items)==1 and items[0]['movie']['movie_id']==case['expected_id'] and bool(items[0].get('synopsis'))
    elif kind=='semantic':return 'revision_manual'
    elif kind=='filter':
        aliases={'ciencia ficcion':['ciencia ficcion','science fiction'],'terror':['terror','horror'],'drama':['drama'],'animacion':['animacion','animation','animated']}
        def valid(i):
            m=i['movie'];year=m['release_year'];genres=' '.join(norm(g.get(k,'')) for g in m.get('genres',[]) for k in ('es','en','mul'))
            def has(g):return any(re.search(r'\b'+re.escape(a)+r'\b',genres) for a in aliases[g])
            return case.get('low',0)<=year<=case.get('high',9999) and all(has(g) for g in case['include']) and all(not has(g) for g in case['exclude'])
        ok=len(items)==case['count'] and len({i['movie']['movie_id'] for i in items})==len(items) and all(valid(i) for i in items)
    elif kind=='abstention':ok=not items and norm(case['expected_text']) in norm(output['message'])
    else:ok=norm(case['expected_text']) in norm(output['message']) and focus==case['expected_id']
    return 'cumple' if ok else 'no_cumple'

def main():
    p=argparse.ArgumentParser();p.add_argument('--limite',type=int,default=30);p.add_argument('--salida',default='resultados');p.add_argument('--reintentar-errores',action='store_true');a=p.parse_args()
    from retrieval import Retriever, display_title
    from conversation import chat_turn
    from generation import MODEL
    cases=json.loads((HERE/'casos.json').read_text(encoding='utf8'))[:a.limite]
    out=HERE/a.salida;out.mkdir(parents=True,exist_ok=True);path=out/'capturas.json'
    rows=json.loads(path.read_text(encoding='utf8')) if path.exists() else []
    engine=Retriever(); manifest=engine.manifest
    metadata={'catalog_sha256':manifest['catalog_sha256'],'chunks':manifest['chunks'],'peliculas':len(engine.records),'modelo_generativo':MODEL,'modelo_embeddings':manifest['model'],'spoilers':False,'umbral':.65}
    mp=out/'config_captura.json'
    if mp.exists() and json.loads(mp.read_text(encoding='utf8'))!=metadata:raise SystemExit('Configuración distinta. Usa otra carpeta --salida.')
    save(mp,metadata)
    original=engine.search; trace=[]
    def traced(*args,**kwargs):
        hits=original(*args,**kwargs)
        trace.extend(doc(d) for h in hits for d in h.get('evidence',[]));return hits
    engine.search=traced
    for c in cases:
        previous=next((r for r in rows if r['id']==c['id']),None)
        if previous and not (a.reintentar_errores and previous['estado']=='error'):continue
        trace.clear();start=time.perf_counter();r={**c}
        print(f"[{c['id']}] {c['question']}",flush=True)
        try:
            focus=None;setup=None
            if c.get('setup'):setup,focus=chat_turn(engine,c['setup'],focus,spoilers=False);trace.clear()
            result,focus=chat_turn(engine,c['question'],focus,spoilers=False)
            cards=[]
            for i in result.get('items',[]):
                m=i['movie'];cards.append(dict(movie_id=m['movie_id'],title=display_title(m),year=m['release_year'],reason=i.get('reason'),synopsis=i.get('synopsis'),status=i.get('status'),evidence=[doc(d) for d in i.get('evidence',[])],reference_evidence=[doc(d) for d in i.get('reference_evidence',[])],synopsis_evidence=[doc(d) for d in i.get('synopsis_evidence',[])]))
            r.update(estado=check(c,result,focus),mensaje=result['message'],focus=focus,consulta_interpretada=result.get('interpreted_question'),cards=cards,recuperados=list(trace),diagnostico=result.get('diagnostics',{}),setup_respuesta=setup['message'] if setup else None)
            if c['kind']=='sinopsis':
                card=cards[0] if len(cards)==1 and cards[0]['movie_id']==c['expected_id'] else {}
                r['response']=card.get('synopsis') or None
                r['retrieved_contexts']=[d['text'] for d in trace if d['text']]
                r['generation_contexts']=[d['text'] for d in card.get('synopsis_evidence',[]) if d['text']] if r['response'] else []
        except Exception as exc:r.update(estado='error',error=f'{type(exc).__name__}: {exc}')
        r['latencia_s']=round(time.perf_counter()-start,3)
        rows=[x for x in rows if x['id']!=c['id']]+[r];rows.sort(key=lambda x:(x['kind']!='sinopsis',x['id']));save(path,rows)
        print(f"  {r['estado']} | {r['latencia_s']} s",flush=True)
    with (out/'pruebas.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['id','kind','question','estado','latencia_s','mensaje','error','manual_criterion'],extrasaction='ignore');writer.writeheader();writer.writerows(rows)
    print('Resultados:',out,flush=True)
if __name__=='__main__':main()
