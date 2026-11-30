"""Memoria explícita de película por sesión, sin modificar el catálogo."""
import re
from retrieval import display_title

REF = re.compile(r'\b(?:parecid[ao]s?|similar(?:es)?|semejantes?)\s+a\s+(?:ella|el|él|esa(?:\s+pel[ií]cula)?|esta(?:\s+pel[ií]cula)?|ese\s+filme|la\s+misma)(?=$|[\s,.?!])',re.I)
PLOT = re.compile(r'^(?:y\s+)?(?:de\s+qu[eé]\s+trata|cu[aá]l\s+es\s+el\s+argumento\s+de)\s+(?:ella|esa(?:\s+pel[ií]cula)?|esta(?:\s+pel[ií]cula)?)$',re.I)
DIRECTOR = re.compile(r'^(?:y\s+)?qui[eé]n(?:es)?\s+(?:la\s+dirigi[oó]|dirigi[oó]\s+(?:esa|esta)\s+pel[ií]cula|es\s+su\s+director(?:a)?)$',re.I)
YEAR = re.compile(r'^(?:y\s+)?(?:en\s+)?qu[eé]\s+a[nñ]o\s+se\s+estren[oó](?:\s+(?:ella|esa\s+pel[ií]cula))?$',re.I)
GENRE = re.compile(r'^(?:y\s+)?(?:qu[eé]\s+g[eé]nero\s+(?:es|tiene)|cu[aá]l\s+es\s+su\s+g[eé]nero)$',re.I)

def resolve_context(question, records, focus=None):
    clean=question.strip(' ¿?¡!.')
    patterns=[(PLOT,'¿De qué trata {}?'),(DIRECTOR,'¿Quién dirigió {}?'),(YEAR,'¿En qué año se estrenó {}?'),(GENRE,'Género de {}')]
    match=REF.search(clean)
    follow=next((template for pattern,template in patterns if pattern.fullmatch(clean)),None)
    if not match and not follow: return question,False
    movie=records.get(focus) if focus else None
    if not movie: return None,True
    # Año explícito para resolver títulos de remakes. El motor reconoce el título limpio.
    title=f"{display_title(movie)} ({movie['release_year']})"
    if match:
        prefix=match.group().split(' a ',1)[0] if ' a ' in match.group() else re.split(r'\s+a\s+',match.group(),maxsplit=1,flags=re.I)[0]
        return clean[:match.start()]+prefix+' a '+title+clean[match.end():],True
    return follow.format(title),True

def chat_turn(engine, question, focus=None, threshold=.65, spoilers=False):
    from rag import ask
    rewritten, used=resolve_context(question,engine.records,focus)
    if rewritten is None:
        return {'message':'¿A qué película te refieres? Indica su título para continuar.','items':[]},None
    output=ask(engine,rewritten,threshold,spoilers)
    # No elegir silenciosamente una película entre varias recomendaciones.
    new_focus=output.get('reference_id')
    if used:
        output['interpreted_question']=rewritten
    return output,new_focus
