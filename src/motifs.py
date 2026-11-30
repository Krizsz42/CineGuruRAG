"""Señales léxicas bilingües, no clasificación semántica certificada."""
import re
from retrieval import norm

PATTERNS={
 'misiones y exploración espacial': r'\b(?:nave[s]? espacial(?:es)?|spacecraft|spaceship[s]?|space mission[s]?|space exploration|astronaut[as]?s?|viaje[s]? espacial(?:es)?|mision(?:es)? (?:espacial(?:es)?|a marte)|interstellar spacecraft|interplanetary|interplanetario[s]?)\b',
 'supervivencia': r'\b(?:supervivencia|sobrevivir|sobreviviente[s]?|superviviente[s]?|survival|survive[s]?|survivor[s]?)\b',
 'amenaza a la humanidad o la Tierra': r'\b(?:supervivencia de la humanidad|extincion (?:de la humanidad|humana)|human extinction|humanity s survival|save (?:earth|humanity)|salvar (?:a la humanidad|la tierra)|amenaz\w* (?:la supervivencia de la humanidad|a la humanidad)|catastrophic global cooling)\b',
 'vida extraterrestre': r'\b(?:extraterrestre[s]?|alienigen\w*|extraterrestrial[s]?|alien (?:life|species|civilization|creature)|ser(?:es)? alienigen\w*)\b',
 'investigación científica': r'\b(?:cientific[oa]s?|scientist[s]?|biolog[oa]s?|biologist[s]?|experimento[s]?|experiment[s]?|astrobiology|astrobiologia)\b',
 'realidades simuladas o sueños compartidos': r'\b(?:simulacion virtual|realidad virtual|mundo simulado|simulated (?:world|reality)|virtual reality|shared dreams?|sueno compartido|suenos compartidos)\b',
 'inteligencia artificial y seres artificiales': r'\b(?:inteligencia artificial|artificial intelligence|intelligent machines|maquinas inteligentes|replicante[s]?|replicant[s]?|androide[s]?|android[s]?)\b',
 'identidad y memoria': r'\b(?:amnesia|memoria implantada|recuerdos implantados|implanted memories|memory loss|perdida de memoria)\b',
 'viajes temporales': r'\b(?:viaj\w* en el tiempo|maquina del tiempo|time travel\w*|time machine|time loop|bucle temporal|viaj\w* al pasado|enviad\w* al pasado)\b',
}
PATTERNS={k:re.compile(v) for k,v in PATTERNS.items()}

def present_motifs(text):
    n=norm(text)
    return {k for k,p in PATTERNS.items() if p.search(n)}

def shared_motifs(a,b):
    return sorted(present_motifs(a)&present_motifs(b))

def matching_evidence(docs,motifs,limit=2):
    ranked=[(len(present_motifs(d['text'])&set(motifs)),i,d) for i,d in enumerate(docs)]
    return [d for n,i,d in sorted(ranked,key=lambda x:(-x[0],x[1])) if n][:limit]
