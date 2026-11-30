import unittest
from posters import fetch_visuals
from cinematic import card_html, data_uri
from test_posters import Response,Session,sample_image
from visual_helpers import filter_question

class V13(unittest.TestCase):
    def test_both_images(self):
        b=sample_image(); s=Session(Response(data={'id':1,'poster_path':'/p.jpg','backdrop_path':'/b.jpg'}),Response(content=b),Response(content=b))
        r=fetch_visuals('1','test-key',s)
        self.assertEqual((r['poster'],r['backdrop'],r['status']),(b,b,'ok'))
        self.assertEqual(len(s.calls),3)
        self.assertIn('/w500/p.jpg',s.calls[1][0]); self.assertIn('/w780/b.jpg',s.calls[2][0])
        for url,kw in s.calls[1:]: self.assertNotIn('params',kw); self.assertNotIn('test-key',url)
    def test_missing_poster(self):
        b=sample_image(); r=fetch_visuals('1','k',Session(Response(data={'id':1,'backdrop_path':'/b.jpg'}),Response(content=b)))
        self.assertIsNone(r['poster']); self.assertEqual(r['backdrop'],b)
    def test_missing_backdrop(self):
        b=sample_image(); r=fetch_visuals('1','k',Session(Response(data={'id':1,'poster_path':'/p.jpg'}),Response(content=b)))
        self.assertEqual(r['poster'],b); self.assertIsNone(r['backdrop'])
    def test_failed_backdrop_keeps_poster(self):
        b=sample_image(); r=fetch_visuals('1','k',Session(Response(data={'id':1,'poster_path':'/p.jpg','backdrop_path':'/b.jpg'}),Response(content=b),Response(404)))
        self.assertEqual(r['poster'],b); self.assertIsNone(r['backdrop'])
    def test_invalid_path(self):
        r=fetch_visuals('1','k',Session(Response(data={'id':1,'poster_path':'https://other.com/p.jpg'})))
        self.assertEqual(r['poster_status'],'ruta_invalida')
    def test_auth(self): self.assertEqual(fetch_visuals('1','k',Session(Response(401)))['status'],'api_http_401')
    def test_id(self): self.assertEqual(fetch_visuals('1','k',Session(Response(data={'id':2})) )['status'],'id_inconsistente')
    def test_without_key(self): self.assertEqual(fetch_visuals('1','',Session())['status'],'sin_clave')
    def test_escape_and_fallback(self):
        text=card_html('<script>',2010,['<i>'],['<b>'],{'synopsis':'<img src=x>','reason':'<x>'})
        self.assertNotIn('<script>',text); self.assertIn('&lt;script&gt;',text); self.assertIn('cg-cover',text); self.assertNotIn('<img src=x>',text); self.assertNotIn('cg-film-bg',text)
    def test_art(self):
        b=sample_image(); text=card_html('Película',2010,[],[],{},b,b,image_credit='Cartel · TMDB')
        self.assertIn('cg-film-bg',text); self.assertIn('cg-film-poster',text); self.assertIn(data_uri(b),text)
    def test_filter(self): self.assertEqual(filter_question('Comedia','Año exacto',2010,None,5,False),'Recomiéndame 5 películas de comedia estrenadas el 2010.')

if __name__=='__main__': unittest.main(verbosity=2)
