# CineGurú

Asistente cinematográfico local en español basado en RAG (Retrieval-Augmented Generation). Proyecto de Inteligencia Artificial — Universidad San Sebastián, Ingeniería Civil Informática. Autor: Cristóbal Vega.

**Versión final seleccionada:** V13 · 28 de noviembre de 2026.

CineGurú permite consultar películas, descubrir historias similares y filtrar recomendaciones mediante lenguaje natural. Recupera información de un catálogo controlado, genera sinopsis con Qwen y presenta fichas cinematográficas con fuentes, carteles y fondos.

| Catálogo | Índice vectorial | Generador | Interfaz |
|---|---|---|---|
| 500 películas | 4.346 fragmentos, 384 dimensiones | Qwen 3.5 4B / Ollama | Streamlit |

## 1. Requisitos

- Windows y Python 3.12 (desarrollo reportado con 3.12.3).
- Ollama instalado y modelo `qwen3.5:4b` disponible.
- Entorno `.venv` de CineGurú con Sentence Transformers, ChromaDB, Streamlit, requests, Pillow, NumPy, y dependencias de ingesta (incluyendo Pandas y BeautifulSoup). No instalar RAGAS en este entorno.
- Modelo `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` disponible en caché o conexión para descargarlo inicialmente.
- Equipo utilizado: 16 GB RAM y NVIDIA RTX 4060 de 8 GB; no son requisitos mínimos certificados. Embeddings en CPU, inferencia local con Ollama.
- API Key de TMDB opcional. Sin ella se pueden consultar las películas, con recursos visuales de respaldo.
- Catálogo, manifiesto e índice de producción compatibles. Los cuatro archivos de documentación no incluyen por sí solos el código, los datos ni los modelos.

## 2. Ejecutar la versión existente

Desde PowerShell, en la raíz del proyecto:

```powershell
cd "D:\proyectos\CineGurú"
.\.venv\Scripts\Activate.ps1
ollama list
python iniciar_cineguru.py
```

Si Ollama no está ejecutándose, iniciar la aplicación Ollama o ejecutar `ollama serve` en otra terminal cuando no exista ya una instancia. Si falta el modelo, ejecutar `ollama pull qwen3.5:4b`.

Alternativa sin activar el entorno:

```powershell
.\.venv\Scripts\python.exe iniciar_cineguru.py
```

Abrir [http://localhost:8501](http://localhost:8501). Detener con Ctrl+C. La interfaz no requiere React ni Node.js. No es necesario reindexar si el catálogo y la colección actual son consistentes.

### Configuración opcional de TMDB

El iniciador detecta `TMDB_API_KEY` o solicita su valor mediante entrada oculta. Presionar Enter sin clave permite continuar. Para evitar repetir la entrada, se puede guardar como variable de entorno del usuario Windows (no cifrada):

```powershell
$secret = Read-Host "API Key de TMDB" -AsSecureString
$key = [System.Net.NetworkCredential]::new("", $secret).Password
[Environment]::SetEnvironmentVariable("TMDB_API_KEY", $key, "User")
$env:TMDB_API_KEY = $key
Remove-Variable secret,key
```

No incluir la clave en Git, archivos Markdown ni capturas. El inicio de Streamlit utiliza el valor de entorno actual. Las imágenes externas requieren Internet.

### Reproducir el entorno en otro equipo

El proyecto actual utiliza un entorno ya instalado. Antes de entregar o trasladar el código, exportar las dependencias exactas del entorno que pasó las pruebas, sin incluir el entorno virtual en el repositorio:

```powershell
.\.venv\Scripts\python.exe -m pip freeze | Set-Content -Encoding utf8 requirements.txt
```

Revisar el archivo resultante para retirar rutas locales o referencias privadas, si existen. No se adjunta un `requirements.txt` inventado: debe obtenerse del entorno real.

En otro equipo, con Python 3.12 y una copia autorizada del código y catálogo, ejecutar desde la raíz:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
ollama pull qwen3.5:4b
```

La compatibilidad de dependencias exportadas y la instalación limpia en otro equipo aún no se han validado. Si no se transfiere un índice compatible, construirlo siguiendo la sección de mantenimiento. No copiar `.venv` entre equipos. No redistribuir el catálogo ni el índice sin revisar sus licencias y atribuciones.

## 3. Uso y demostración

| Función | Consulta de ejemplo |
|---|---|
| Sinopsis | ¿De qué trata Interstellar (2014)? |
| Dato factual | ¿Quién dirigió Interstellar (2014)? |
| Contexto | ¿Quién la dirigió? (después de consultar una película) |
| Temática | Recomiéndame películas sobre viajes en el tiempo |
| Similares | Recomiéndame películas similares a The Matrix (1999) |
| Filtros | Recomiéndame tres películas de ciencia ficción de los años 2010 |
| Exclusión | Dame tres películas de ciencia ficción sin terror |
| Abstención | ¿Quién dirigió Zorbax Película Inexistente XYZ? |

El modo sin spoilers está habilitado por defecto (interruptor «Permitir spoilers» desactivado); no garantiza ausencia total de detalles de trama. Consultar las fuentes y evidencias para verificar afirmaciones. Los resultados pueden variar entre ejecuciones. Las recomendaciones temáticas pueden demorar más que las consultas factuales.

También se puede consultar el motor sin interfaz:

```powershell
.\.venv\Scripts\python.exe src\rag.py --diagnostico --consulta "¿Quién dirigió Interstellar (2014)?"
```

## 4. Estructura del proyecto

```text
CineGurú/
├── .streamlit/config.toml
├── .venv/                        # entorno local; no versionar
├── .venv-ragas/                  # entorno de evaluación; no versionar
├── assets/                      # fondo, manifiesto Commons y recursos
├── chroma_db/                   # índice persistente local
├── data/processed/
│   ├── movies.json
│   ├── index_manifest.json
│   ├── ingestion_errors.json
│   ├── pilot_summary.csv
│   └── expansion/
├── src/
│   ├── ingestion.py
│   ├── expand_catalog.py
│   ├── repair_metadata.py
│   ├── indexing.py
│   ├── retrieval.py
│   ├── motifs.py
│   ├── generation.py
│   ├── descriptions.py
│   ├── conversation.py
│   └── rag.py
├── evaluacion/
│   ├── casos.json
│   ├── capturar.py
│   ├── puntuar.py
│   ├── requirements-ragas.txt
│   ├── validar_mantenimiento.py
│   ├── resultados/              # evaluación inicial
│   ├── resultados_v13/          # respaldo de la línea base
│   ├── resultados_v14/          # experimento
│   └── resultados_mantenimiento.json
├── app.py
├── posters.py
├── cinematic.py
├── visual_helpers.py
├── descargar_imagenes.py
├── iniciar_cineguru.py
├── MovieSummaries.tar.gz        # fuente CMU original
├── test_v13.py / test_posters.py / test_year_exact.py
├── intent.md
├── spec.md
├── idsd.md
└── README.md
```

Árbol resumido: puede haber otros archivos de prueba o documentación. Mantener los respaldos fuera de la carpeta activa.

## 5. Pruebas y evaluación reproducible

Cerrar Streamlit. Mantener Ollama disponible y conservar resultados históricos.

```powershell
.\.venv\Scripts\python.exe -m unittest test_v13 test_posters test_year_exact
.\.venv\Scripts\python.exe evaluacion\validar_mantenimiento.py
```

La segunda prueba utiliza una copia temporal reducida: no modifica el índice de producción. Su ejecución del 28-11-2026 fue satisfactoria.

Para instalar el entorno de evaluación (solo si aún no existe):

```powershell
.\.venv\Scripts\python.exe -m venv .venv-ragas
.\.venv-ragas\Scripts\python.exe -m pip install -r evaluacion\requirements-ragas.txt
ollama pull bge-m3
```

Para una nueva evaluación completa, utilizar una carpeta de salida distinta y no mezclar versiones:

```powershell
.\.venv\Scripts\python.exe evaluacion\capturar.py --limite 30 --salida resultados_nueva_prueba
.\.venv-ragas\Scripts\python.exe evaluacion\puntuar.py --salida resultados_nueva_prueba
```

Los scripts guardan progreso. `--reintentar-errores` permite reintentar fallos sin alterar valores exitosos. No sustituir una puntuación inválida por cero ni cambiar el juez dentro de la misma serie.

| Resultados observados V13 | Valor |
|---|---:|
| Sinopsis generadas | 15/15 |
| Faithfulness | 79,60% (15/15 válidas) |
| Answer Relevancy | 54,64% (15/15 válidas) |
| Context Precision | 93,15% (15/15 válidas) |
| Context Recall | 100% (14/15 válidas) |
| Pruebas funcionales automáticas | 13/13 |
| Recomendaciones de revisión manual | 2 |
| Latencia mediana del conjunto | 1,261 s |

El mismo Qwen actúa como juez RAGAS 0.2.15, con BGE-M3 para relevancia. Hubo un fallo de formato para recall de Coco. El experimento V14 aumentó ligeramente la fidelidad comparable, pero redujo relevancia; se eligió V13. Ver [spec.md](spec.md) para el análisis completo. Las métricas de contexto corresponden a sinopsis, no al ranking de recomendaciones temáticas.

## 6. Mantenimiento del catálogo e índice

**No ejecutar una reindexación durante la defensa si la base actual funciona.** Si se necesita actualizar datos, primero cerrar Streamlit y respaldar `movies.json`, `index_manifest.json` y `chroma_db` como conjunto. Revisar los cambios de datos y su procedencia.

Para construir o reconstruir el índice a partir del catálogo existente:

```powershell
.\.venv\Scripts\python.exe src\indexing.py --consulta "exploracion espacial"
```

Comprobar conteos, colección activa y recuperación. Si el catálogo se modificó y el índice no terminó de construirse, no iniciar la interfaz hasta restablecer consistencia o restaurar los respaldos. No borrar las colecciones antiguas sin verificar su uso. Los scripts de ingesta y expansión pueden consultarse con `--help`; la publicación de cambios requiere revisión explícita. No existe una tarea de actualización remota automática validada.

## 7. Solución de problemas

| Problema | Acción |
|---|---|
| Python no encuentra dependencias | Usar el ejecutable de `.venv`; reservar `.venv-ragas` para evaluar. |
| Ollama no responde | Verificar que esté activo y que `ollama list` incluya el modelo. |
| Error de hash o conteo | Revisar catálogo, manifiesto y colección; restaurar conjunto compatible o reconstruir tras respaldo. |
| Error HNSW | No eliminar producción. Conservar respaldo y revisar `src/indexing.py`; la mitigación actual no garantiza durabilidad universal. |
| TMDB no carga | Revisar conexión, ID y clave; usar portadas de respaldo. No divulgar la clave. |
| RAGAS no interpreta JSON | Registrar métrica inválida; reintentar en la misma configuración o documentar limitación. |
| Sin resultados | Verificar título/año o flexibilizar filtros; el catálogo es limitado. |

## 8. Fuentes, atribuciones y limitaciones

- [Wikidata](https://www.wikidata.org/wiki/Wikidata:Licensing): metadatos CC0.
- [Wikipedia / Wikimedia](https://foundation.wikimedia.org/wiki/Terms_of_Use): argumentos con licencia y atribución por registro; generalmente CC BY-SA 4.0 salvo excepciones.
- [CMU Movie Summary Corpus](https://www.cs.cmu.edu/~ark/personas/): respaldo narrativo histórico. Conservar atribución y revisar condiciones de distribución.
- [Wikimedia Commons](https://commons.wikimedia.org/): recursos con licencia individual; revisar `assets/visual_manifest.json`.
- [TMDB](https://www.themoviedb.org/): carteles y banners, uso visual según condiciones aplicables. *This product uses the TMDB API but is not endorsed or certified by TMDB.*

No se declara una licencia única del conjunto de código, textos e imágenes. Los carteles no se presumen libres. El diseño de Figma se adaptó a Streamlit. El proyecto no está desplegado públicamente, no reproduce películas, no cuenta con actualización remota programada y no garantiza precisión absoluta.

## 9. Documentación técnica

- [intent.md](intent.md): problema, intención, objetivos y alcance.
- [spec.md](spec.md): requisitos, datos, parámetros, pruebas y evaluación.
- [idsd.md](idsd.md): diseño técnico y auditoría; formato docente por confirmar.

La documentación corresponde a la versión seleccionada V13, con resultados reales de la evaluación y mantenimiento. Se elaboró a partir de la Solemne 2 y la implementación; la pauta definitiva de Solemne 3 no está disponible.
