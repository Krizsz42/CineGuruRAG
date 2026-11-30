"""RAGAS real, local, con reanudación por métrica. No modifica el motor."""
import argparse,csv,json,math,os,statistics,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
os.environ['RAGAS_DO_NOT_TRACK']='true'
os.environ['LANGCHAIN_TRACING_V2']='false'
os.environ['LANGSMITH_TRACING']='false'
METRICS=['faithfulness','answer_relevancy','context_precision','context_recall']
def save(path,obj):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8');tmp.replace(path)
def main():
    p=argparse.ArgumentParser();p.add_argument('--salida',default='resultados');p.add_argument('--juez',default='qwen3.5:4b');p.add_argument('--embeddings',default='bge-m3');p.add_argument('--reintentar-errores',action='store_true');a=p.parse_args()
    from ragas import SingleTurnSample
    from ragas.metrics import Faithfulness, ResponseRelevancy, LLMContextPrecisionWithReference, LLMContextRecall
    from ragas.llms import LangchainLLMWrapper
    from ragas.embeddings import LangchainEmbeddingsWrapper
    from ragas.run_config import RunConfig
    from langchain_ollama import ChatOllama,OllamaEmbeddings
    import ragas
    out=HERE/a.salida;captures=json.loads((out/'capturas.json').read_text(encoding='utf8'));cases=[r for r in captures if r['kind']=='sinopsis']
    if not cases:raise SystemExit('Primero ejecuta capturar.py.')
    config={'ragas':ragas.__version__,'juez':a.juez,'embeddings_evaluacion':a.embeddings,'captura':json.loads((out/'config_captura.json').read_text(encoding='utf8'))}
    cp=out/'config_ragas.json'
    if cp.exists() and json.loads(cp.read_text(encoding='utf8'))!=config:raise SystemExit('Configuración distinta: conserva los resultados anteriores y usa otra carpeta.')
    save(cp,config)
    base='http://127.0.0.1:11434'
    llm=LangchainLLMWrapper(ChatOllama(model=a.juez,base_url=base,temperature=0,num_ctx=8192,num_predict=2048,reasoning=False,client_kwargs={'timeout':180}))
    embeddings=LangchainEmbeddingsWrapper(OllamaEmbeddings(model=a.embeddings,base_url=base))
    rc=RunConfig(timeout=240,max_retries=2,max_workers=1)
    metrics={'faithfulness':Faithfulness(llm=llm),'answer_relevancy':ResponseRelevancy(llm=llm,embeddings=embeddings),'context_precision':LLMContextPrecisionWithReference(llm=llm),'context_recall':LLMContextRecall(llm=llm)}
    for m in metrics.values():m.init(rc)
    path=out/'metricas_detalle.json';scores=json.loads(path.read_text(encoding='utf8')) if path.exists() else {}
    for r in cases:
        row=scores.setdefault(r['id'],{}); print(f"[{r['id']}] {r['question']}",flush=True)
        for name,m in metrics.items():
            old=row.get(name)
            if old and old['estado']=='ok':continue
            if old and old['estado']=='error' and not a.reintentar_errores:continue
            generation=name in ('faithfulness','answer_relevancy');contexts=r.get('generation_contexts' if generation else 'retrieved_contexts',[])
            if not contexts or (generation and not r.get('response')):
                row[name]={'valor':None,'estado':'sin_contexto_o_respuesta'};save(path,scores);continue
            sample=SingleTurnSample(user_input=r['question'],response=r.get('response') or '',reference=r['reference'],retrieved_contexts=contexts)
            try:
                val=float(m.single_turn_score(sample))
                if not math.isfinite(val):raise ValueError('RAGAS devolvió NaN/Inf')
                row[name]={'valor':val,'estado':'ok'};print(f'  {name}: {val:.4f}',flush=True)
            except Exception as exc:
                row[name]={'valor':None,'estado':'error','error':f'{type(exc).__name__}: {exc}'};print(f'  {name}: ERROR {exc}',flush=True)
            save(path,scores)
    with (out/'ragas.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=['id','question']+METRICS+[m+'_estado' for m in METRICS]);w.writeheader()
        for r in cases:
            row=scores.get(r['id'],{});w.writerow({'id':r['id'],'question':r['question'],**{m:row.get(m,{}).get('valor') for m in METRICS},**{m+'_estado':row.get(m,{}).get('estado','pendiente') for m in METRICS}})
    summary={}
    for m in METRICS:
        vals=[scores.get(r['id'],{}).get(m,{}).get('valor') for r in cases];valid=[v for v in vals if v is not None];summary[m]={'media':statistics.mean(valid) if valid else None,'validas':len(valid),'total':len(cases)}
    funcs=[r for r in captures if r['kind']!='sinopsis'];auto=[r for r in funcs if r['kind']!='semantic'];manual=[r for r in funcs if r['kind']=='semantic'];lat=[r['latencia_s'] for r in captures if r['estado']!='error']
    result={'config':config,'casos_ragas_capturados':len(cases),'sinopsis_generadas':sum(bool(r.get('response')) for r in cases),'metricas':summary,'pruebas_funcionales_automaticas':{'cumplen':sum(r['estado']=='cumple' for r in auto),'total':len(auto)},'revision_manual_pendiente':len(manual),'latencia_mediana_s':statistics.median(lat) if lat else None,'casos_con_error':sum(r['estado']=='error' for r in captures)}
    save(out/'resumen.json',result);print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
