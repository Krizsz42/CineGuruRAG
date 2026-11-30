"""Safe visual HTML: no model-generated markup, no API secrets."""
import base64
from html import escape
from visual_helpers import cover_html


def data_uri(data):
    if not data: return ''
    kind='png' if data.startswith(b'\x89PNG\r\n\x1a\n') else 'jpeg'
    return 'data:image/'+kind+';base64,'+base64.b64encode(data).decode('ascii')


def card_html(title, year, genres, directors, item, poster=None, backdrop=None, genre_keys=(), image_credit=''):
    e=lambda s: escape(str(s or ''),quote=True)
    status=item.get('status','metadata')
    tags=''.join('<span>'+e(g)+'</span>' for g in genres[:5])
    if len(genres)>5: tags+=f'<span>+{len(genres)-5}</span>'
    if poster:
        visual=f'<img class="cg-film-poster" src="{data_uri(poster)}" alt="{e(title)}">'
    else:
        visual=cover_html(title,year,genre_keys)
    bg=f'<div class="cg-film-bg" style="background-image:url({data_uri(backdrop)})"></div>' if backdrop else ''
    description=item.get('synopsis')
    if description:
        synopsis=f'<p class="cg-film-synopsis">{e(description)}</p><div class="cg-small">Sinopsis generada a partir de fuentes; exactitud no certificada.</div>'
    elif item.get('synopsis_excerpt'):
        synopsis='<p class="cg-film-synopsis">No se generó una sinopsis. Extracto original disponible en las fuentes.</p>'
    elif item.get('synopsis_unavailable') or status=='source_only':
        synopsis='<p class="cg-film-synopsis">No se pudo generar una sinopsis. Consulta las fuentes.</p>'
    else: synopsis=''
    reason=item.get('reason')
    why=f'<div class="cg-why"><strong>✧ {"¿Por qué aparece?" if status=="candidate" else "Motivo de la selección"}</strong><p>{e(reason)}</p></div>' if reason else ''
    label={'candidate':'Similitud documental · señales temáticas automáticas','auto_reviewed':'Revisión automática · no garantiza exactitud','source_only':'Fuente disponible · sin resumen validado'}.get(status,'')
    return (f'<article class="cg-film">{bg}<div class="cg-film-shade"></div><div class="cg-film-art">{visual}<small>{e(image_credit or "Portada gráfica · no oficial")}</small></div>'
            f'<div class="cg-film-info"><div class="cg-film-year">{e(year)}</div><h2>{e(title)}</h2><div class="cg-tags">{tags}</div>'
            f'<div class="cg-director">{("Dirección: "+e(", ".join(directors))) if directors else ""}</div><div class="cg-small">{e(label)}</div>{synopsis}{why}</div></article>')
