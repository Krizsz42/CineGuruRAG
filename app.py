"""CineGurú V13: diseño Figma adaptado a Streamlit; motor RAG sin cambios."""
import sys
import json
import html
import os
from posters import fetch_visuals, movie_tmdb_id, LOGO_URL, NOTICE
from cinematic import card_html, data_uri
from visual_helpers import cover_html, filter_question
from pathlib import Path
import streamlit as st

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'src'))
from retrieval import Retriever, display_title, named_labels, genre_set
from conversation import chat_turn

ASSETS = ROOT / "assets"
TMDB_KEY = os.getenv("TMDB_API_KEY", "").strip()
try:
    VISUALS = json.loads((ASSETS / "visual_manifest.json").read_text(encoding="utf-8"))
except (OSError, ValueError):
    VISUALS = {}

st.set_page_config(page_title="CineGurú",page_icon="🎬",layout="wide")
st.markdown("""<style>
.stApp {background:#101218;color:#f4f3f0}
[data-testid="stSidebar"] {background:#191c25;border-right:1px solid #2b303b}
[data-testid="stHeader"] {background:rgba(16,18,24,.93)}
.block-container {max-width:1160px;padding-top:2.3rem;padding-bottom:5rem}
.cg-brand {display:flex;align-items:center;gap:12px;margin:0 0 20px}
.cg-logo {border:1px solid #e6bb73;border-radius:14px;width:44px;height:44px;display:grid;place-items:center;color:#e6bb73;font-weight:800;letter-spacing:-1px;background:#24232a;font-size:18px}
.cg-name {font-size:24px;font-weight:750;letter-spacing:-.8px;line-height:1.15;color:#f5f5f5}
.cg-tag {font-size:11px;letter-spacing:2px;text-transform:uppercase;color:#a8adb8;margin-top:5px}
.cg-hero {background:radial-gradient(ellipse at 90% 10%,#433728 0%,transparent 62%),linear-gradient(135deg,#242832,#171a22);border:1px solid #383943;border-radius:20px;padding:clamp(20px,4vw,46px);margin:8px 0 24px}
.cg-kicker {font-size:11px;font-weight:700;letter-spacing:2px;color:#e6bb73;text-transform:uppercase}
.cg-hero h1 {font-size:clamp(30px,5vw,48px);line-height:1.12;letter-spacing:-1.6px;margin:12px 0;color:#f5f5f5;font-weight:750}
.cg-hero p {max-width:600px;color:#c0c3cc;font-size:16px;line-height:1.6;margin:0}
.cg-placeholder {min-height:190px;background:linear-gradient(145deg,#282e3a,#151821);border:1px solid #393e4a;border-radius:12px;display:flex;flex-direction:column;align-items:center;justify-content:center;color:#e6bb73;font-size:28px;gap:9px}
.cg-placeholder span {font-size:9px;letter-spacing:2px;text-transform:uppercase;color:#a8adb8}
[data-testid="stChatMessage"] {border:1px solid #292e38;background:#181b24;border-radius:16px;padding:14px}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius:14px}
[data-testid="stExpander"] details {border-color:#373c47;border-radius:10px}
.stButton button {border-radius:10px;min-height:42px}
[data-testid="stChatInput"] {border-radius:14px}
[data-testid="stMetricValue"] {color:#e6bb73;font-weight:650}
.cg-footer {font-size:11px;color:#999eaa;margin:20px 0}
.cg-cover {aspect-ratio:2/3;min-height:180px;display:flex;flex-direction:column;justify-content:space-between;padding:14px;border:1px solid #ffffff22;border-radius:12px;overflow:hidden;position:relative;background:linear-gradient(155deg,var(--cover-a),#151821 78%);color:#f6f3ee}
.cg-cover:before {content:"";position:absolute;inset:9px;border:1px solid #ffffff19;border-radius:7px;pointer-events:none}
.cg-cover small {font-size:9px;letter-spacing:1.8px;color:#f4d39a;z-index:1}
.cg-cover strong {font-size:clamp(13px,1.65vw,21px);line-height:1.15;overflow-wrap:anywhere;z-index:1}
.cg-cover em {font-size:12px;color:#d0d3dc;font-style:normal;z-index:1}
.cg-brand {margin-bottom:26px}
.cg-hero {padding:38px 42px;min-height:190px}
.cg-hero h1 {font-size:clamp(26px,4vw,48px)}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {background:transparent;border:0;padding:8px 0}
[data-testid="stSidebar"] [data-testid="stMetricValue"] {font-size:30px}
[data-testid="stImage"] img {border-radius:10px;object-fit:contain;max-width:100%}
@media(max-width:640px){.cg-cover{min-height:140px;max-width:180px}.cg-hero{padding:22px}.block-container{padding-top:2rem}}

.cg-hero {position:relative;isolation:isolate;overflow:hidden;background:#101218;border:0;text-align:center;padding:clamp(40px,8vh,94px) 12px 34px;margin:0;min-height:310px}
.cg-hero:before {content:"";position:absolute;inset:0;z-index:-2;background-image:var(--hero-img,none);background-size:cover;background-position:center right;opacity:.65}
.cg-hero:after {content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(0deg,#101218 0%,rgba(16,18,24,.15) 58%,rgba(16,18,24,.45)),linear-gradient(90deg,#101218 3%,rgba(16,18,24,.4) 72%,rgba(16,18,24,.55))}
.cg-hero h1 {font-size:clamp(40px,5.8vw,76px);line-height:1.02;letter-spacing:-.045em;font-weight:600;margin:22px 0 18px;padding:0}
.cg-hero h1 em {font-family:Georgia,serif;font-weight:400;color:#e6bb73}
.cg-hero p {margin:auto;max-width:550px;font-size:16px;color:#b9bfcb}
.cg-brand {margin:0 0 20px}.cg-logo{transform:rotate(-5deg)}
[data-testid="stSidebar"] {background:#151820}
[data-testid="stSidebar"] .stButton button {border-color:#e6bb7355;background:#e6bb7310;color:#e6bb73}
[data-testid="stChatMessage"] {border:0;background:transparent;padding:8px 0}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {margin-left:auto;width:fit-content;max-width:90%;background:#242730;border:1px solid #373b45;border-radius:16px;padding:14px}
.cg-film {position:relative;isolation:isolate;overflow:hidden;display:grid;grid-template-columns:minmax(140px,190px) minmax(0,1fr);gap:24px;align-items:center;padding:22px;border:1px solid #ffffff24;border-radius:18px;background:#1e2129;box-shadow:0 12px 30px #0003;transition:border-color .18s,box-shadow .18s}
.cg-film:hover {border-color:#e6bb7355;box-shadow:0 16px 35px #0005}
.cg-film-bg {position:absolute;inset:-6px;z-index:-2;background-size:cover;background-position:center;filter:blur(4px);opacity:.85}
.cg-film-shade {position:absolute;inset:0;z-index:-1;background:linear-gradient(90deg,rgba(15,17,23,.26),rgba(15,17,23,.69) 38%,rgba(15,17,23,.88)),linear-gradient(0deg,rgba(15,17,23,.85),transparent 75%)}
.cg-film-art {min-width:0;align-self:center}.cg-film-art small{display:block;color:#bdc1cb;font-size:10px;margin-top:7px;overflow-wrap:anywhere}
.cg-film-poster {display:block;width:100%;aspect-ratio:2/3;object-fit:contain;background:#151820;border-radius:10px;box-shadow:0 12px 30px #0009}
.cg-film-info {min-width:0}.cg-film-year{font-size:12px;letter-spacing:1.5px;color:#e6bb73}.cg-film h2{font-size:clamp(23px,3vw,34px);line-height:1.12;margin:7px 0 12px;padding:0;letter-spacing:-.8px;overflow-wrap:anywhere;color:#f5f5f5}
.cg-tags{display:flex;gap:6px;flex-wrap:wrap}.cg-tags span{border:1px solid #ffffff25;border-radius:20px;background:#ffffff0c;padding:4px 9px;font-size:11px;color:#d4d6dd}
.cg-director{margin:12px 0 8px;color:#c0c4cc;font-size:13px}.cg-film-synopsis{font-size:15px;line-height:1.6;margin:10px 0;color:#e4e5e9;overflow-wrap:anywhere}.cg-small{font-size:11px;color:#b9bdc8;line-height:1.4}
.cg-why{border-left:2px solid #e6bb73;border-radius:0 10px 10px 0;background:#0b0d1255;padding:10px 13px;margin-top:14px}.cg-why strong{color:#e6bb73;font-size:12px}.cg-why p{margin:5px 0 0;color:#d3d5dc;font-size:13px;line-height:1.5;overflow-wrap:anywhere}
@media(max-width:700px){.cg-film{grid-template-columns:1fr;padding:16px;gap:14px}.cg-film-art{width:min(175px,65%);justify-self:center}.cg-film-shade{background:linear-gradient(0deg,#11131bf5,#11131b88)}.cg-hero h1{font-size:44px}.cg-hero{padding:50px 10px 24px}.block-container{padding-left:1rem;padding-right:1rem}.cg-cover{min-height:0}}

</style>""",unsafe_allow_html=True)

@st.cache_resource
def load_engine():
    return Retriever()

@st.cache_data(ttl=900, max_entries=120, show_spinner=False)
def cached_visuals(movie_id, api_key):
    return fetch_visuals(movie_id, api_key)


def movie_visuals(m):
    tmdb_id=movie_tmdb_id(m)
    result={}
    if TMDB_KEY and st.session_state.get('cg_tmdb_enabled',True) and tmdb_id and not st.session_state.get('cg_tmdb_blocked'):
        result=cached_visuals(tmdb_id,TMDB_KEY)
        if result.get('status') in ('api_http_401','api_http_403','api_http_429','conexion_o_respuesta_invalida'):
            st.session_state.cg_tmdb_blocked=result['status']
    poster,backdrop=result.get('poster'),result.get('backdrop')
    tmdb_used=bool(poster or backdrop)
    credit='Cartel · TMDB' if poster else ''
    commons=None
    qid=m['movie_id']
    if not poster:
        img=VISUALS.get(qid,{})
        local=ASSETS/'commons'/(qid+'.jpg')
        if img and local.is_file():
            try:
                poster=local.read_bytes()
                credit=img['kind']+' · '+img['artist']+' · '+img['license']
                commons=img
            except OSError: pass
    return poster,backdrop,credit,tmdb_used,commons


def queue_question(question):
    st.session_state.cg_pending=question


def show_response(output, reveal, turn_id):
    st.markdown(output['message'])
    if output.get('items'): st.caption(f"{len(output['items'])} película(s) mostrada(s)")
    if output.get('interpreted_question'): st.caption('Consulta interpretada: '+output['interpreted_question'])
    for i,item in enumerate(output.get('items',[])):
        m=item['movie']
        genres=named_labels(m.get('genres'))
        directors=named_labels(m.get('directors'))
        poster,backdrop,credit,tmdb_used,commons=movie_visuals(m)
        st.markdown(card_html(display_title(m),m['release_year'],genres,directors,item,poster,backdrop,genre_set(m),credit),unsafe_allow_html=True)
        if tmdb_used:
            st.caption('Recursos visuales: TMDB')
            st.markdown(f"[Ficha visual en TMDB](https://www.themoviedb.org/movie/{movie_tmdb_id(m)})")
        if commons:
            st.markdown(f"[Archivo y créditos]({commons['file_page_url']})")
            if commons.get('license_url'): st.markdown(f"[Licencia]({commons['license_url']})")
        st.button('✧ Ver películas similares',key=f'cg_sim_{turn_id}_{i}',on_click=queue_question,args=(f"Recomiéndame películas parecidas a {display_title(m)} ({m['release_year']}).",))
        with st.expander("Fuentes y evidencia"):
            if genres: st.caption('Géneros registrados: '+ ' · '.join(genres))
            if item.get('distance') is not None: st.caption(f"Distancia coseno: {item['distance']:.4f} (menor = mayor similitud; el orden también puede considerar señales temáticas)")
            if item.get('metadata_url'): st.markdown(f"[Wikidata · CC0]({item['metadata_url']})")
            if item.get('synopsis_evidence'):
                st.caption('Fragmentos entregados al modelo o utilizados para el extracto. No implica verificación de cada afirmación.')
            if item.get('synopsis_excerpt') and reveal:
                st.caption('Extracto inicial en idioma original · '+item.get('synopsis_excerpt_language',''))
                st.write(item['synopsis_excerpt'])
            all_evidence=item.get('evidence',[])+item.get('reference_evidence',[])+item.get('synopsis_evidence',[])
            for e in {e['id']:e for e in all_evidence}.values():
                meta=e['meta']
                st.markdown(f"[{meta['source']} · {e['id']}]({meta['source_url']})")
                st.caption(f"{meta.get('license','')} · Revisión: {meta.get('revision_id','')} · {meta.get('attribution','')}")
                if reveal: st.write(e.get('quote') or e['text'])
            if not reveal: st.caption("Fragmentos ocultos para evitar spoilers. Los artículos enlazados pueden contenerlos.")
    if output.get('diagnostics'):
        with st.expander('Diagnóstico de recuperación'):
            st.json(output['diagnostics'])

try:
    with st.spinner("Cargando el índice local..."):
        engine=load_engine()
except Exception as exc:
    st.error(f"No se pudo abrir el índice: {exc}")
    st.stop()
if 'cg_history' not in st.session_state: st.session_state.cg_history=[]
if 'cg_focus' not in st.session_state: st.session_state.cg_focus=None
with st.sidebar:
    st.markdown('<div class="cg-brand"><div class="cg-logo">CG</div><div><div class="cg-name">CineGurú</div><div class="cg-tag">Tu guía cinematográfica</div></div></div>',unsafe_allow_html=True)
    if st.button("Nuevo chat",use_container_width=True):
        st.session_state.cg_history=[]
        st.session_state.cg_focus=None
        st.session_state.pop('cg_pending',None)
        st.rerun()
    spoilers=st.toggle("Permitir spoilers",value=False)
    reveal=st.toggle("Mostrar fragmentos (pueden contener spoilers)",value=False,disabled=not spoilers)
    st.divider()
    st.caption("Catálogo local")
    st.metric("Películas",len(engine.records))
    st.metric("Fragmentos",engine.manifest['chunks'])
    st.caption("Wikipedia · Wikidata · CMU · Commons")
    st.caption(f"{sum((ASSETS / 'commons' / (qid+'.jpg')).is_file() for qid in VISUALS)} recursos visuales revisados disponibles")
    st.caption("Memoria de película activa durante esta sesión. Nuevo chat la reinicia.")
    active=engine.records.get(st.session_state.cg_focus)
    if active:
        st.caption('EN CONTEXTO')
        st.write(display_title(active)+f" ({active['release_year']})")
        st.button('Consultar película en contexto',on_click=queue_question,args=(f"¿De qué trata {display_title(active)} ({active['release_year']})?",),use_container_width=True)
    st.divider()
    st.markdown("### Filtros rápidos")
    genre=st.selectbox("Género",["Cualquiera","Ciencia ficción","Comedia","Drama","Terror","Suspenso","Acción","Romance","Aventura","Fantasía","Animación"])
    period=st.selectbox("Año",["Cualquier año","Año exacto","Intervalo","Década"])
    low=high=None
    if period=="Año exacto":
        low=st.number_input("Estreno",1900,2026,2010,step=1)
    elif period=="Intervalo":
        low=st.number_input("Desde",1900,2026,2010,step=1)
        high=st.number_input("Hasta",1900,2026,2026,step=1)
    elif period=="Década":
        low=st.selectbox("Década",list(range(2020,1899,-10)))
    quantity=st.slider("Recomendaciones",1,20,3)
    exclude=st.checkbox("Excluir terror")
    submitted=st.button("Buscar películas",use_container_width=True)
    st.divider()
    st.caption("CINEGURÚ · V13")
    st.toggle("Imágenes de TMDB", value=bool(TMDB_KEY), disabled=not TMDB_KEY, key="cg_tmdb_enabled")
    if not TMDB_KEY:
        st.caption("Sin API Key: inicia con python iniciar_cineguru.py")
    if st.session_state.get('cg_tmdb_blocked'):
        st.warning('TMDB temporalmente no disponible: '+st.session_state.cg_tmdb_blocked)
        if st.button('Reintentar TMDB'):
            st.session_state.pop('cg_tmdb_blocked', None)
            cached_visuals.clear()
            st.rerun()
    st.markdown("#### Créditos")
    st.markdown(f'<a href="https://www.themoviedb.org" target="_blank" rel="noopener noreferrer"><img src="{LOGO_URL}" alt="TMDB" width="76"></a>', unsafe_allow_html=True)
    st.caption(NOTICE)
    st.caption('TMDB se usa solo para carteles y fondos; no forma parte de las respuestas del RAG.')
    st.caption("Las sinopsis generadas pueden contener errores o revelar detalles de la trama, incluso con spoilers desactivados.")
suggestion=None
if submitted:
    try: suggestion=filter_question(genre,period,low,high,quantity,exclude)
    except ValueError as exc: st.sidebar.warning(str(exc))
if not st.session_state.cg_history:
    try: hero=data_uri((ASSETS/'cinematic-hero.jpg').read_bytes())
    except OSError: hero=''
    st.markdown(f'<div class="cg-hero" style="--hero-img:url({hero})"><div class="cg-kicker">✧ ASISTENTE CINEMATOGRÁFICO CON IA</div><h1>¿Qué te gustaría<br><em>ver hoy?</em></h1><p>Déjate guiar por historias que conectan contigo. Recomiendo, comparo y exploro el cine a tu lado.</p></div>',unsafe_allow_html=True)
    st.markdown("#### Explora a tu manera")
    examples=[("Películas similares","Recomiéndame películas parecidas a Matrix."),
              ("Descubre una historia","¿De qué trata Project Hail Mary?"),
              ("Filtra por género y año","Recomiéndame cinco películas de comedia estrenadas después del 2010."),
              ("Encuentra datos de cine","¿Quién dirigió Interstellar?")]
    for i in range(0,len(examples),2):
        for j,col in enumerate(st.columns(2)):
            label,question=examples[i+j]
            with col:
                if st.button(label,key=f"cg_example_{i+j}",use_container_width=True): suggestion=question
                st.caption(question)
    st.markdown('<div class="cg-footer">Búsqueda semántica · Fuentes consultables · Memoria durante el chat</div>',unsafe_allow_html=True)
for turn_id,turn in enumerate(st.session_state.cg_history):
    with st.chat_message("user"): st.write(turn['question'])
    with st.chat_message("assistant", avatar="🎬"):
        if turn.get('spoilers') and not spoilers:
            st.caption("Respuesta anterior con spoilers ocultada.")
        else: show_response(turn['output'],reveal and spoilers,turn_id)
typed=st.chat_input("Pregúntame sobre películas...")
pending=st.session_state.pop('cg_pending',None)
q=typed or suggestion or pending
if q:
    with st.chat_message("user"): st.write(q)
    with st.chat_message("assistant", avatar="🎬"):
        with st.spinner("Consultando CineGurú..."):
            try: output,st.session_state.cg_focus=chat_turn(engine,q,st.session_state.cg_focus,spoilers=spoilers)
            except Exception as exc: output={'message':f"No se pudo completar la consulta: {exc}",'items':[]}
    st.session_state.cg_history.append({'question':q,'output':output,'spoilers':spoilers})
    st.rerun()
