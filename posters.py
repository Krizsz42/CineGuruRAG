"""TMDB only for visuals. No writes to catalog or vector index."""
import io
import os
import re
import requests
from PIL import Image

LOGO_URL = 'https://www.themoviedb.org/assets/v4/logos/v2/blue_short-8e7b30f73a4020692ccca9c88bafe5dcb6f8a62a4c6bc55cd9ba82bb2cd95f6c.svg'
NOTICE = 'This product uses the TMDB API but is not endorsed or certified by TMDB.'


def movie_tmdb_id(movie):
    ids = movie.get('tmdb_ids') or []
    if len(ids) != 1:
        return None
    value = str(ids[0])
    return value if re.fullmatch(r'[1-9][0-9]{0,9}', value) else None


def fetch_poster(movie_id, api_key, session=requests):
    """Return (image bytes or None, status). Never expose key in exceptions."""
    if not api_key:
        return None, 'sin_clave'
    if not movie_id or not re.fullmatch(r'[1-9][0-9]{0,9}', str(movie_id)):
        return None, 'sin_id'
    try:
        r = session.get(f'https://api.themoviedb.org/3/movie/{movie_id}',
                        params={'api_key': api_key, 'language': 'es-ES'},
                        timeout=(3, 7), allow_redirects=False)
        if r.status_code != 200:
            return None, f'api_http_{r.status_code}'
        data = r.json()
        if str(data.get('id')) != str(movie_id):
            return None, 'id_inconsistente'
        path = data.get('poster_path')
        if not path:
            return None, 'sin_cartel'
        if not isinstance(path, str) or not re.fullmatch(r'/[A-Za-z0-9_-]+\.(?:jpg|jpeg|png)', path, re.I):
            return None, 'ruta_invalida'
        # The key is sent only to the API, never to the image CDN.
        with session.get('https://image.tmdb.org/t/p/w342'+path,
                         timeout=(3, 8), allow_redirects=False, stream=True) as img:
            if img.status_code != 200:
                return None, f'imagen_http_{img.status_code}'
            buf = bytearray()
            for chunk in img.iter_content(chunk_size=65536):
                buf.extend(chunk)
                if len(buf) > 3_000_000:
                    return None, 'imagen_demasiado_grande'
        with Image.open(io.BytesIO(buf)) as picture:
            if picture.format not in ('JPEG', 'PNG') or picture.width*picture.height > 4_000_000:
                return None, 'imagen_invalida'
            picture.verify()
        return bytes(buf), 'ok'
    except (requests.RequestException, ValueError, OSError, TypeError, AttributeError, Image.DecompressionBombError):
        return None, 'conexion_o_respuesta_invalida'


def _fetch_visual_image(path, size, session):
    if not path:
        return None, 'sin_imagen'
    if not isinstance(path, str) or not re.fullmatch(r'/[A-Za-z0-9_-]+\.(?:jpg|jpeg|png)', path, re.I):
        return None, 'ruta_invalida'
    try:
        with session.get('https://image.tmdb.org/t/p/'+size+path, timeout=(3, 8), allow_redirects=False, stream=True) as img:
            if img.status_code != 200:
                return None, f'imagen_http_{img.status_code}'
            buf = bytearray()
            for chunk in img.iter_content(chunk_size=65536):
                buf.extend(chunk)
                if len(buf) > 3_000_000:
                    return None, 'imagen_demasiado_grande'
        with Image.open(io.BytesIO(buf)) as picture:
            if picture.format not in ('JPEG','PNG') or picture.width*picture.height > 4_000_000:
                return None, 'imagen_invalida'
            picture.verify()
        return bytes(buf), 'ok'
    except (requests.RequestException, ValueError, OSError, TypeError, AttributeError, Image.DecompressionBombError):
        return None, 'conexion_o_respuesta_invalida'


def fetch_visuals(movie_id, api_key, session=requests):
    """One metadata request; poster and backdrop fail independently. RAM only."""
    result={'poster':None,'backdrop':None,'status':'sin_clave'}
    if not api_key: return result
    if not movie_id or not re.fullmatch(r'[1-9][0-9]{0,9}',str(movie_id)):
        result['status']='sin_id'; return result
    try:
        r=session.get(f'https://api.themoviedb.org/3/movie/{movie_id}',params={'api_key':api_key,'language':'es-ES'},timeout=(3,7),allow_redirects=False)
        if r.status_code!=200:
            result['status']=f'api_http_{r.status_code}'; return result
        data=r.json()
        if str(data.get('id'))!=str(movie_id):
            result['status']='id_inconsistente'; return result
        result['poster'],result['poster_status']=_fetch_visual_image(data.get('poster_path'),'w500',session)
        result['backdrop'],result['backdrop_status']=_fetch_visual_image(data.get('backdrop_path'),'w780',session)
        result['status']='ok' if result['poster'] or result['backdrop'] else 'sin_imagen'
        return result
    except (requests.RequestException, ValueError, OSError, TypeError, AttributeError):
        result['status']='conexion_o_respuesta_invalida'; return result
