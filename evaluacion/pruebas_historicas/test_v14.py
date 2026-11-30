import unittest,sys
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parent/'src'))
from descriptions import add_descriptions
M={'movie_id':'Q1','title':'Prueba','narrative':{'language':'en'}}
D={'id':'Q1-0000','text':'A scientist wakes on a spacecraft and cannot remember his mission. He searches for help.','meta':{'movie_id':'Q1'}}
class E:
    def documents(self,q):return [D]
def reply(text, reason='stop'):
    r=Mock();r.json.return_value={'message':{'content':text},'done_reason':reason};return r
class Tests(unittest.TestCase):
    @patch('descriptions.requests.post')
    def test_normal(self,p):
        p.return_value=reply('Un científico despierta en una nave espacial sin recordar su misión.')
        items=[{'movie':M}];d={};add_descriptions(E(),items,diagnostics=d)
        self.assertEqual(items[0]['synopsis_evidence'],[D]);self.assertEqual(d['sinopsis_generadas'],1)
        self.assertNotIn('format',p.call_args.kwargs['json'])
    @patch('descriptions.requests.post')
    def test_empty(self,p):
        p.return_value=reply('');items=[{'movie':M}];d={};add_descriptions(E(),items,diagnostics=d)
        self.assertNotIn('synopsis',items[0]);self.assertIn('synopsis_excerpt',items[0]);self.assertIn('vacía',d['errores_sinopsis'][0]['error'])
    @patch('descriptions.requests.post')
    def test_truncated(self,p):
        p.return_value=reply('Un científico despierta en una nave espacial','length');items=[{'movie':M}];add_descriptions(E(),items);self.assertNotIn('synopsis',items[0])
    @patch('descriptions.requests.post')
    def test_wrong_document(self,p):
        items=[{'movie':{**M,'movie_id':'Q2'}}];add_descriptions(E(),items);p.assert_not_called();self.assertTrue(items[0]['synopsis_unavailable'])
    @patch('descriptions.requests.post')
    def test_prompt_y_contexto(self,p):
        p.return_value=reply('Un científico despierta en una nave espacial sin recordar su misión.')
        add_descriptions(E(),[{'movie':M}])
        payload=p.call_args.kwargs['json']; system=payload['messages'][0]['content']
        self.assertIn('conflicto principal',system)
        self.assertIn('verifica quién realiza cada acción',system)
        self.assertIn('No reveles desenlaces',system)
        self.assertIn(D['text'],payload['messages'][1]['content'])
        self.assertEqual(payload['options']['temperature'],0)
    @patch('descriptions.requests.post')
    def test_spoilers(self,p):
        p.return_value=reply('Un científico despierta en una nave espacial sin recordar su misión.')
        add_descriptions(E(),[{'movie':M}],spoilers=True)
        system=p.call_args.kwargs['json']['messages'][0]['content']
        self.assertIn('acontecimientos posteriores respaldados',system)
        self.assertNotIn('No reveles desenlaces',system)
if __name__=='__main__': unittest.main()
