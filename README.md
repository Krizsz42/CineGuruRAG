# CineGurú — Entrega para evaluación

Asistente cinematográfico en español basado en RAG (Retrieval-Augmented Generation).

**Catálogo:** 500 películas  
**Índice:** 4.346 fragmentos en ChromaDB  
**Modelo generativo:** Qwen 3.5 4B mediante Ollama  
**Embeddings:** paraphrase-multilingual-MiniLM-L12-v2  
**Interfaz:** Streamlit

## Requisitos del computador

- Windows 10 u 11 de 64 bits.
- Python 3.12.
- Ollama instalado.
- Conexión a Internet para instalar dependencias y descargar los modelos la primera vez.
- Se recomiendan 16 GB de RAM. En equipos sin GPU compatible, la generación puede ser más lenta.

## Instalación y ejecución

1. Extraer todo el ZIP en una carpeta local, por ejemplo `C:\CineGuru`. No ejecutar desde dentro del ZIP.
2. Instalar Python 3.12 desde https://www.python.org/downloads/. Durante la instalación, marcar **Add Python to PATH**.
3. Instalar Ollama desde https://ollama.com/download/windows.
4. Abrir Ollama y esperar a que esté iniciado.
5. Hacer doble clic en `Iniciar_Cineguru.bat`.

El iniciador crea el entorno virtual `.venv`, instala PyTorch CPU desde el índice oficial, instala el resto de dependencias, comprueba Ollama y descarga `qwen3.5:4b` si todavía no está instalado.

La primera instalación puede tardar y descargar varios GB. No cerrar la ventana durante el proceso. En ejecuciones posteriores, el iniciador reutiliza el entorno creado.

Cuando Streamlit inicie, abrir http://localhost:8501. Para detenerlo, presionar `Ctrl + C` en la ventana de la aplicación.

## API Key de TMDB

Esta copia preparada para el profesor incluye un archivo `.env` con la clave TMDB que el propietario proporcionó para esta entrega. El iniciador la carga automáticamente; no debería solicitarla de nuevo.

**Importante:** compartir este ZIP únicamente directamente con el profesor. No subirlo a GitHub público, no publicarlo en foros ni reenviarlo a terceros, porque contiene una credencial. Si se necesita distribuir el proyecto a otras personas, generar una copia sin `.env` y configurar una clave individual en cada equipo.

TMDB se utiliza para obtener recursos visuales; no es necesaria para las funciones centrales de consulta y recomendación.

## Qué incluye

- `app.py`: interfaz Streamlit.
- `src/`: ingesta, preparación, indexación, recuperación, generación y conversación.
- `data/processed/`: catálogo procesado y manifiesto del índice.
- `chroma_db/`: índice vectorial existente.
- `assets/`: recursos visuales y manifiestos.
- `evaluacion/`: casos de prueba, capturas y resultados RAGAS.
- `spec.md`, `intent.md`, `idsd.md`: documentación técnica.
- `requirements.txt`: dependencias de ejecución.
- `Iniciar_Cineguru.bat`: instalador y lanzador para Windows.
- `.env`: configuración TMDB de esta copia de entrega.

## Consultas de demostración

- ¿De qué trata Interstellar (2014)?
- ¿Quién dirigió Interstellar (2014)?
- Recomiéndame tres películas de ciencia ficción de los años 2010.
- Recomiéndame películas similares a The Matrix (1999).
- Dame tres películas de ciencia ficción sin terror.

## Consideraciones

- La primera ejecución puede descargar el modelo de embeddings de Sentence Transformers.
- Ollama debe estar ejecutándose para generar respuestas.
- El catálogo y ChromaDB incluidos corresponden a la versión preparada para la defensa. No borrar `chroma_db/` ni `data/processed/`.
- El rendimiento depende del hardware disponible.
