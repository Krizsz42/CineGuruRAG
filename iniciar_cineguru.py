"""Inicia CineGurú y guarda localmente una API Key TMDB opcional."""
import os
import subprocess
import sys
from pathlib import Path
from getpass import getpass

from dotenv import load_dotenv, set_key

root = Path(__file__).resolve().parent
env_file = root / ".env"

load_dotenv(env_file)
api_key = os.getenv("TMDB_API_KEY", "").strip()

if not api_key:
    print("\nTMDB es opcional. Presiona Enter para continuar sin carteles/fondos.")
    api_key = getpass("Ingresa tu API Key de TMDB (entrada oculta): ").strip()
    if api_key:
        set_key(str(env_file), "TMDB_API_KEY", api_key)
        print("Clave guardada localmente en .env. No compartas ese archivo.")

env = os.environ.copy()
if api_key:
    env["TMDB_API_KEY"] = api_key

raise SystemExit(
    subprocess.call(
        [sys.executable, "-m", "streamlit", "run", str(root / "app.py")],
        cwd=root,
        env=env,
    )
)
