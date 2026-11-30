"""Descarga opcional de los archivos revisados. No toca movies.json ni ChromaDB."""
import json, time, io
from pathlib import Path
from urllib.parse import urlparse
import requests
from PIL import Image

ROOT=Path(__file__).resolve().parent/'assets'

def main():
    data=json.loads((ROOT/'visual_manifest.json').read_text(encoding='utf-8'))
    out=ROOT/'commons';out.mkdir(exist_ok=True)
    contact=input('Correo de contacto o perfil Wikimedia (para User-Agent): ').strip()
    if not contact: print('Sin contacto; no se realizarán solicitudes.');return
    session=requests.Session(); session.headers['User-Agent']=f'CineGuru/1.1 (proyecto universitario; contacto: {contact})'
    for q,m in data.items():
        target=out/(q+'.jpg')
        if target.exists():
            print(q,'ya descargada');continue
        url=m['thumbnail_url']
        try:
            if urlparse(url).hostname not in {'thumb.wikimedia.org','upload.wikimedia.org'}: raise ValueError('Host no permitido')
            response=session.get(url,timeout=25,allow_redirects=False)
            response.raise_for_status()
            if response.status_code!=200 or len(response.content)>15_000_000: raise ValueError('Respuesta de imagen inválida')
            with Image.open(io.BytesIO(response.content)) as im: im.verify()
            # Se conservan los bytes originales (miniatura JPEG de Commons), sin recorte ni modificación.
            with Image.open(io.BytesIO(response.content)) as im:
                if im.format!='JPEG': raise ValueError('Formato inesperado')
            tmp=target.with_suffix('.tmp');tmp.write_bytes(response.content);tmp.replace(target)
            print(q,m['title'],'OK')
        except Exception as exc: print(q,m['title'],'no descargada:',exc)
        time.sleep(1)
    print(f'Disponibles: {sum((out/(q+".jpg")).is_file() for q in data)}/{len(data)}')

if __name__=='__main__':main()
