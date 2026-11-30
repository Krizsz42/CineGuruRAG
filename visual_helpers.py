"""Funciones visuales puras; no modifican el motor RAG."""
from html import escape

PALETTES = {'ciencia ficcion':'#253e66','terror':'#662d3d','comedia':'#70502d','drama':'#4c405d','romance':'#673b55','accion':'#4e4534','animacion':'#245b55','fantasia':'#413f72','suspenso':'#384e53','aventura':'#455d39'}

def cover_html(title, year, genres):
    color=next((color for genre,color in PALETTES.items() if genre in genres),'#363f50')
    return f'<div class="cg-cover" style="--cover-a:{color}"><small>CINEGURÚ / CINE</small><strong>{escape(str(title))}</strong><em>{escape(str(year))}</em></div>'

def filter_question(genre, period, low, high, quantity, exclude):
    if genre=='Terror' and exclude: raise ValueError('No puedes incluir y excluir terror al mismo tiempo.')
    if genre=='Cualquiera' and period=='Cualquier año' and not exclude: raise ValueError('Selecciona al menos un filtro.')
    q=f'Recomiéndame {int(quantity)} '+('película' if int(quantity)==1 else 'películas')
    if genre!='Cualquiera': q+=' de '+genre.lower()
    if period=='Año exacto': q+=(' estrenada' if int(quantity)==1 else ' estrenadas')+f' el {int(low)}'
    elif period=='Intervalo':
        if low>high: raise ValueError('El año inicial debe ser menor o igual al final.')
        q+=(' estrenada' if int(quantity)==1 else ' estrenadas')+f' entre {int(low)} y {int(high)}'
    elif period=='Década':
        q+=(' estrenada' if int(quantity)==1 else ' estrenadas')+f' entre {int(low)} y {min(int(low)+9,2026)}'
    if exclude: q+=' sin terror'
    return q+'.'
