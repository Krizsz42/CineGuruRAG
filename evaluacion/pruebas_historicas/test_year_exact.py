import unittest
from unittest.mock import patch
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
from retrieval import parse_filters, metadata_only, matches, Retriever

def movie(i,year,genre):
    return {'movie_id':f'Q{i}','title':f'Película {i}','release_year':year,'genres':[{'es':genre}]}
class Engine:
    records={m['movie_id']:m for m in [movie(1,2010,'comedia'),movie(2,2025,'comedia'),movie(3,2026,'terror')]}
    metadata_search=Retriever.metadata_search
    def search(self,*args,**kwargs): raise AssertionError('No debe consultar vectores para filtros puros')
from rag import ask

class ExactYearTests(unittest.TestCase):
    def test_exact_variants(self):
        for phrase in ('estrenadas el 2010','estrenadas en 2010','del 2010','del año 2010','estrenadas en el año 2010','estrenadas 2010','de 2010'):
            with self.subTest(phrase=phrase):
                q='Recomiéndame cinco películas de comedia '+phrase
                f=parse_filters(q)
                self.assertEqual((f['low'],f['high']),(2010,2010))
                self.assertTrue(metadata_only(q,f))
                for y in (2009,2011,2025,2026):
                    self.assertFalse(matches(movie(1,y,'comedia'),f))
                self.assertTrue(matches(movie(1,2010,'comedia'),f))
    def test_comparisons(self):
        for phrase,bounds in [('después del 2010',(2011,None)),('antes del 2010',(None,2009)),('desde el año 2010',(2010,None)),('hasta el año 2010',(None,2010)),('entre 2010 y 2020',(2010,2020)),('entre el 2010 y el 2020',(2010,2020)),('de los años 80',(1980,1989))]:
            with self.subTest(phrase=phrase):
                f=parse_filters('películas de comedia '+phrase)
                self.assertEqual((f['low'],f['high']),bounds)
    @patch('rag.add_descriptions',side_effect=lambda engine,items,*args:items)
    def test_exact_year_count_and_shortage(self,desc):
        engine=Engine()
        rows=[movie(i,2010,'comedia') for i in range(10,16)]+[movie(20,2025,'comedia'),movie(21,2026,'comedia'),movie(22,2010,'terror')]
        engine.records={m['movie_id']:m for m in rows}
        for count,word in [(1,'una'),(3,'tres'),(5,'cinco')]:
            o=ask(engine,f'Recomiéndame {word} películas de comedia estrenadas el 2010.')
            self.assertEqual(len(o['items']),count)
            self.assertTrue(all(i['movie']['release_year']==2010 for i in o['items']))
        o=ask(Engine(),'Recomiéndame cinco películas de comedia estrenadas el 2010.')
        self.assertEqual(len(o['items']),1)
        self.assertEqual(o['items'][0]['movie']['release_year'],2010)
        o=ask(Engine(),'Recomiéndame cinco películas de comedia estrenadas el 2026.')
        self.assertEqual(o['items'],[])
if __name__=='__main__':unittest.main()
