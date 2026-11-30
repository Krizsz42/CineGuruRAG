"""Pruebas sin red, sin modelos ni Chroma; ejecutar python src/test_regression.py."""
import unittest
from unittest.mock import patch, Mock
from repair_metadata import director_ids, resolve_directors
from retrieval import parse_filters, metadata_only, matches
from generation import verify_items
from rag import ask

class Tests(unittest.TestCase):
    def test_director(self):
        def claim(qid, rank='normal'):
            return {'rank':rank,'mainsnak':{'datavalue':{'value':{'id':qid}}}}
        entity={'id':'Q13417189','lastrevid':123,'claims':{'P57':[{'rank':'preferred','mainsnak':{}},claim('Q25191'),claim('Q123','deprecated')]}}
        self.assertEqual(director_ids(entity),['Q25191'])
        api=Mock(); api.get.side_effect=[{'entities':{'Q13417189':entity}},{'entities':{'Q25191':{'labels':{'mul':{'value':'Christopher Nolan'}}}}}]
        names,rev=resolve_directors(api,{'movie_id':'Q13417189'})
        self.assertEqual(names[0]['mul'],'Christopher Nolan'); self.assertEqual(rev,123)
        eng=Mock(); eng.resolve.return_value=[{'movie_id':'Q13417189','title':'Interstellar','release_year':2014,'directors':names}]
        self.assertIn('Christopher Nolan',ask(eng,'¿Quién dirigió Interstellar?')['message'])
    def test_metadata_filters(self):
        q='Películas de suspenso estrenadas entre 2020 y 2026.'; f=parse_filters(q)
        self.assertTrue(metadata_only(q,f)); self.assertTrue(matches({'release_year':2020,'genres':[{'es':'cine de suspenso'}]},f))
        self.assertFalse(matches({'release_year':2014,'genres':[{'es':'cine de suspenso'}]},f))
        self.assertFalse(matches({'release_year':2020,'genres':[{'es':'cine de terror'}]},parse_filters('viajes en el tiempo que no sean de terror')))
    def test_verifier(self):
        def item(qid): return {'movie':{'movie_id':qid,'title':qid},'reason':'ejemplo','evidence':[{'quote':'cita textual de prueba'}]}
        response=Mock(); response.json.return_value={'message':{'content':'{"approved":["Q1","Q99"]}'}}
        with patch('generation.requests.post',return_value=response):
            self.assertEqual([i['movie']['movie_id'] for i in verify_items('prueba',[item('Q1'),item('Q2')])],['Q1'])
        self.assertEqual(verify_items('prueba',[]),[])

    def test_fallback_after_rejection(self):
        eng=Mock()
        reference={'movie_id':'Q1','title':'Matrix','release_year':1999}
        movie={'movie_id':'Q2','title':'Otra película','release_year':1982}
        eng.resolve.return_value=[reference]
        e={'id':'fragmento','text':'Texto narrativo de prueba','meta':{'source':'Wikipedia'}}
        eng.documents.return_value=[e]
        eng.search.return_value=[{'movie':movie,'distance':.4,'evidence':[e]}]
        with patch('rag.generate',return_value=[]):
            output=ask(eng,'Recomiéndame películas similares a Matrix.')
        self.assertEqual(output['items'][0]['status'],'candidate')
        self.assertIn('no fue validada',output['items'][0]['reason'])
        self.assertNotIn('Resultados con citas comprobadas',output['message'])
        self.assertEqual(output['diagnostics']['recuperados'],1)

    def test_time_candidate_and_no_outside_domain_fallback(self):
        from rag import documentary_candidates
        e={'id':'e','text':'Utilizan una máquina del tiempo.','meta':{}}
        h={'movie':{'movie_id':'Q2','title':'Ejemplo','genres':[{'es':'película de viajes en el tiempo'}]},'distance':None,'evidence':[e]}
        self.assertEqual(documentary_candidates([h],time_theme=True)[0]['status'],'candidate')
        self.assertEqual(documentary_candidates([h]),[])
        eng=Mock(); eng.search.return_value=[h]
        with patch('rag.generate',return_value=[]):
            self.assertEqual(ask(eng,'¿Cómo se prepara una pizza?')['items'],[])

    def test_plot_rejection(self):
        eng=Mock(); movie={'movie_id':'Q1','title':'Ejemplo','release_year':2026}
        eng.resolve.return_value=[movie]
        eng.search.return_value=[{'movie':movie,'distance':None,'evidence':[{'id':'e','text':'texto','meta':{}}]}]
        with patch('rag.generate',return_value=[]):
            out=ask(eng,'¿De qué trata Ejemplo?')
        self.assertEqual(out['items'][0]['status'],'source_only')
        self.assertIn('sin resumen validado',out['message'])

if __name__=='__main__': unittest.main()
