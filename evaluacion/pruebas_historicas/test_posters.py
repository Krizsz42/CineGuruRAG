import unittest
import io
from PIL import Image
from posters import movie_tmdb_id, fetch_poster

class Response:
    def __init__(self, status=200, data=None, content=b''):
        self.status_code=status; self.data=data; self.content=content
    def json(self): return self.data
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def iter_content(self,chunk_size): yield self.content
class Session:
    def __init__(self,*responses): self.responses=iter(responses); self.calls=[]
    def get(self,url,**kw): self.calls.append((url,kw)); return next(self.responses)

def sample_image():
    b=io.BytesIO(); Image.new('RGB',(50,75),'red').save(b,format='JPEG'); return b.getvalue()

class Posters(unittest.TestCase):
    def test_ids(self):
        self.assertEqual(movie_tmdb_id({'tmdb_ids':['157336']}),'157336')
        self.assertIsNone(movie_tmdb_id({'tmdb_ids':[]}))
        self.assertIsNone(movie_tmdb_id({'tmdb_ids':['1','2']}))
        self.assertIsNone(movie_tmdb_id({'tmdb_ids':['../1']}))
    def test_success(self):
        b=sample_image(); s=Session(Response(data={'id':1,'poster_path':'/example.jpg'}),Response(content=b))
        self.assertEqual(fetch_poster('1','key',s),(b,'ok'))
        self.assertEqual(s.calls[0][1]['params']['api_key'],'key')
        self.assertNotIn('params',s.calls[1][1]); self.assertNotIn('key',s.calls[1][0])
    def test_no_key(self): self.assertEqual(fetch_poster('1','',Session()),(None,'sin_clave'))
    def test_no_id(self): self.assertEqual(fetch_poster(None,'key',Session()),(None,'sin_id'))
    def test_no_poster(self): self.assertEqual(fetch_poster('1','key',Session(Response(data={'id':1,'poster_path':None}))),(None,'sin_cartel'))
    def test_auth(self): self.assertEqual(fetch_poster('1','key',Session(Response(401))),(None,'api_http_401'))
    def test_rate(self): self.assertEqual(fetch_poster('1','key',Session(Response(429))),(None,'api_http_429'))
    def test_wrong_id(self): self.assertEqual(fetch_poster('1','key',Session(Response(data={'id':2,'poster_path':'/example.jpg'}))),(None,'id_inconsistente'))
    def test_invalid_path(self): self.assertEqual(fetch_poster('1','key',Session(Response(data={'id':1,'poster_path':'https://other.com/x.jpg'}))),(None,'ruta_invalida'))
    def test_invalid_image(self): self.assertEqual(fetch_poster('1','key',Session(Response(data={'id':1,'poster_path':'/example.jpg'}),Response(content=b'invalid'))),(None,'conexion_o_respuesta_invalida'))

if __name__=='__main__': unittest.main(verbosity=2)
