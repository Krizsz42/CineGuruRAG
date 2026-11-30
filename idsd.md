# CineGurú — IDSD: documento de diseño técnico

**Autor:** Cristóbal Vega · Universidad San Sebastián · Inteligencia Artificial  
**Versión:** V13 · **Fecha:** 28-11-2026

> Nota de alcance: se utiliza `idsd.md` como documento de diseño técnico de la implementación. La expansión oficial de la sigla IDSD, su plantilla y sus apartados obligatorios no han sido confirmados por el docente. La estructura que sigue es propuesta, no un formato docente verificado.

## 1. Decisiones de arquitectura

CineGurú implementa una arquitectura modular de dos procesos principales: preparación/indexación y recuperación/generación. La interfaz Streamlit ejecuta el motor Python; ChromaDB conserva la base vectorial local y Ollama sirve el modelo generativo en el mismo equipo. TMDB se consulta exclusivamente desde la capa visual. No se necesita React, Vercel ni un servidor vectorial remoto para la versión de defensa.

```mermaid
flowchart TD
    W[Wikidata: metadatos] --> I[Ingesta y normalización]
    P[Wikipedia: argumentos] --> I
    C[CMU: respaldo narrativo] --> I
    I --> J[movies.json]
    J --> S[Segmentación: 120 tokens / 24 overlap]
    S --> E[MiniLM multilingüe: 384 dimensiones]
    E --> D[(ChromaDB local)]
    D --> M[index_manifest.json]
    U[Usuario] --> A[Streamlit / app.py]
    A --> R[Conversación y enrutamiento RAG]
    J --> R
    M --> R
    D --> R
    R --> G[Ollama / Qwen 3.5 4B]
    G --> V[Respuesta, evidencias y fichas]
    R --> V
    T[TMDB API] --> V
    K[Commons / portada de respaldo] --> V
    V --> U
```

El diagrama representa el flujo lógico, no una dependencia de red entre todos los módulos. La ruta factual puede omitir embeddings y LLM. La ruta visual no cambia la respuesta textual ni el índice.

## 2. Componentes y responsabilidades

| Componente | Responsabilidad | Entrada → salida |
|---|---|---|
| `src/ingestion.py` | Consulta de fuentes, normalización, procedencia y argumentos. | Fuentes externas y CMU → registros JSON. |
| `src/expand_catalog.py` | Ampliación controlada del catálogo y registro de incidencias. | Candidatos → catálogo de expansión/publicación. |
| `src/repair_metadata.py` | Correcciones de metadatos, especialmente directores. | Catálogo → registros corregidos. |
| `src/indexing.py` | Segmentación, embeddings, persistencia y versionado. | Catálogo → colección Chroma y manifiesto. |
| `src/retrieval.py` | Resolver título, interpretar filtros, recuperar y ordenar candidatos. | Consulta/QID/filtros → resultados con evidencia. |
| `src/motifs.py` | Señales narrativas para apoyar similitud. | Textos → motivos identificados. |
| `src/conversation.py` | Contexto explícito de película durante la sesión. | Pregunta y QID previo → pregunta resuelta y nuevo contexto. |
| `src/rag.py` | Enrutamiento y construcción de respuesta. | Pregunta resuelta → mensaje, fichas y diagnóstico. |
| `src/generation.py` | Explicaciones de recomendaciones, citas y revisión automática. | Candidatos y evidencia → ítems validados o abstención. |
| `src/descriptions.py` | Sinopsis por película, procedencia y extracto alternativo. | Hasta cuatro fragmentos iniciales → sinopsis o respaldo. |
| `app.py` | Chat, filtros, fichas, citas y estado de sesión. | Acción del usuario → llamada al motor y visualización. |
| `posters.py`, `cinematic.py`, `visual_helpers.py` | Imágenes, fondos, composición y respaldos. | Registro + recursos visuales → presentación. |
| `iniciar_cineguru.py` | Obtención local de credencial opcional e inicio Streamlit. | Entorno → proceso de aplicación. |
| `evaluacion/` | Captura, métricas, comprobaciones y mantenimiento aislado. | Casos y motor → archivos de resultados. |

## 3. Diseño de ingesta e indexación

1. Resolver cada película mediante QID de Wikidata y comprobar su identidad y año; conservar nombres alternativos y metadatos.
2. Obtener argumento de Wikipedia con preferencia por español; usar inglés si corresponde o respaldo CMU cuando no existe argumento aprovechable. Registrar incidentes; no forzar registros sin evidencia.
3. Validar QID único, argumento, licencia y hash de contenido. Mantener el documento original separado de sus fragmentos.
4. Usar el tokenizador real de MiniLM para generar ventanas de hasta 120 tokens totales, incluidos especiales, con 24 de solapamiento. Conservar offsets del texto; evitar truncamiento.
5. Generar vectores normalizados de 384 dimensiones en CPU, en lotes de 32. Almacenar documento, vector y metadatos en ChromaDB con distancia coseno.
6. Calcular un identificador de versión mediante hash de configuración y catálogo. Crear/reutilizar la colección correspondiente, comprobar conteos y realizar una consulta de prueba.
7. Publicar el manifiesto mediante reemplazo de archivo temporal al finalizar. El recuperador verifica hash de catálogo y conteo de colección antes de usarla.

El tamaño de 400 tokens con 50 de solapamiento de Solemne 2 se redujo a 120/24 para ajustarse a la longitud de entrada de MiniLM. La selección de 500 películas reemplazó la propuesta de hasta 42.306 registros CMU; Wikipedia se convirtió en fuente narrativa principal.

### Esquema lógico y cardinalidad

```mermaid
erDiagram
    PELICULA ||--|| DOCUMENTO_NARRATIVO : contiene
    DOCUMENTO_NARRATIVO ||--o{ FRAGMENTO : segmenta
    FRAGMENTO ||--|| VECTOR : representa
    COLECCION ||--o{ VECTOR : almacena
    MANIFIESTO ||--|| COLECCION : selecciona
    PELICULA ||--o{ RECURSO_VISUAL : puede_tener
```

Es un esquema conceptual, no un esquema SQL. La película y el documento se almacenan en JSON; los fragmentos y vectores, en ChromaDB. Los recursos visuales de TMDB no se almacenan en la colección. Campos y parámetros detallados en [spec.md](spec.md).

## 4. Recuperación y generación

```mermaid
sequenceDiagram
    actor U as Usuario
    participant A as Streamlit
    participant C as conversation.py
    participant R as rag.py / retrieval.py
    participant D as ChromaDB / catálogo
    participant L as Ollama
    U->>A: Pregunta en español
    A->>C: Pregunta, contexto, spoilers
    C->>R: Consulta interpretada
    alt Consulta factual de metadatos
        R->>D: Resolver título y datos
        D-->>R: Registro y procedencia
    else Sinopsis, filtros o recomendación
        R->>D: Seleccionar por QID, filtros o similitud
        D-->>R: Registros y fragmentos
        R->>L: Instrucciones y evidencia pertinente
        L-->>R: Sinopsis o justificación
        R->>R: Validar estructura y citas cuando corresponda
    end
    R-->>C: Mensaje, fichas, evidencias
    C-->>A: Respuesta y contexto
    A-->>U: Chat con imágenes y fuentes
```

### Estrategias de consulta

- **Metadatos:** director, género y año se consultan en el registro resuelto. No se necesita generación para estos datos.
- **Filtros:** se normalizan género y año, se selecciona el catálogo compatible y se generan sinopsis si procede.
- **Sinopsis:** se resuelve el título y se utilizan los primeros cuatro fragmentos propios. `descriptions.py` solicita una o dos frases en español de 20–45 palabras (instrucción del prompt); valida formato y longitud con una tolerancia mayor. El texto puede contener errores pese a las restricciones. La evidencia se adjunta desde los fragmentos efectivamente enviados, no mediante citas inventadas por el modelo.
- **Temática:** se embebe la consulta, se aplica el filtro de QID permitidos y umbral de distancia 0,65, se agrupa por película y se generan explicaciones con citas. En viajes en el tiempo se añade búsqueda por motivos explícitos, incluso si algún candidato no supera el umbral vectorial; no se inventa distancia.
- **Similares:** se muestrean fragmentos de referencia y su centroide, se recuperan coincidencias y se reordena con distancia global, géneros y motivos compartidos. Las explicaciones documentales no equivalen necesariamente a una recomendación validada por un juez.

El modelo generativo se invoca a través de `http://127.0.0.1:11434/api/chat` con `qwen3.5:4b`. Los fragmentos se tratan como datos y las instrucciones del sistema limitan la respuesta a la evidencia proporcionada. La verificación de citas exactas aplica a las explicaciones de recomendación que pasan por `generation.py`; no valida cada afirmación de las sinopsis.

## 5. Interfaz y recursos externos

Streamlit conserva en `session_state` el historial, QID de contexto y preferencias. El botón de películas similares genera una consulta real al motor. La V13 adapta el diseño Figma con póster vertical a la izquierda, backdrop difuminado y degradado, fuentes y controles nativos.

TMDB usa `tmdb_ids` ya presentes en Wikidata. Se consulta un ID único; la clave se envía a la API y no al CDN de imágenes. Se validan rutas y contenido de imagen, se limita la descarga y se conserva caché temporal en memoria de 15 minutos. Ante ausencia de ID, clave o imagen se usa un recurso Commons revisado disponible localmente o portada tipográfica. TMDB no es fuente de conocimiento para el RAG y no se descargan sus imágenes de forma masiva permanente.

## 6. Mantenimiento, consistencia y recuperación

- Detener la aplicación antes de publicar cambios; respaldar conjuntamente catálogo, manifiesto y base vectorial. No mezclar versiones.
- Incorporar, modificar o retirar registros; ejecutar `src/indexing.py` para reconstruir la colección activa. El hash y los IDs de fragmento cambian cuando cambia el contenido.
- El manifiesto nuevo se publica únicamente tras verificar conteo y recuperación. Entre cambios del catálogo e indexación puede existir una inconsistencia temporal: el recuperador debe rechazarla, no servir datos incompatibles.
- La colección anterior se conserva físicamente como respaldo. Para una eventual limpieza, revisar primero su relación con los manifiestos y disponer de una copia externa.
- Mitigación de un fallo HNSW observado en Windows/Chroma 1.5.9: `sync_threshold = max(100000, len(rows)+1)`. Es una solución de alcance limitado, no una garantía de durabilidad frente a fallos ni de escalabilidad.

### Evidencia experimental de mantenimiento

| Indicador | Fase A | Fase B |
|---|---|---|
| Películas | Interstellar y The Matrix | Interstellar modificado y Back to the Future |
| Fragmentos | 36 | 72 |
| Conteo Chroma | 36 | 72 |
| Tiempo de indexación observado | 44,92 s | 14,09 s |
| Dimensión / máximo de tokens | 384 / 120 | 384 / 120 |

Prueba aislada `evaluacion/validar_mantenimiento.py`, ejecutada el 28-11-2026. Confirmó reapertura, cambio de colección, altas/bajas, sustitución de IDs modificados, respaldo de la colección anterior y catálogo/manifiesto de producción intactos. No compara tiempos en condiciones idénticas ni prueba una actualización remota programada.

## 7. Evaluación y decisiones técnicas

La línea base V13 alcanzó Faithfulness 79,60%, Answer Relevancy 54,64%, Context Precision 93,15%, Context Recall 100% sobre 14 casos válidos, y 13/13 pruebas funcionales automáticas. La variante V14 cambió solamente el prompt de sinopsis. Comparando los 14 casos de fidelidad comunes, pasó de 81,72% a 82,94%; la relevancia disminuyó de 54,64% a 50,14%. Se seleccionó V13 por el balance de resultados, no por superioridad estadística demostrada. Ver metodología y cobertura en [spec.md](spec.md).

## 8. Auditoría (preguntas de Solemne 2)

**¿Cómo se sabe que el sistema usa documentos de la versión más reciente almacenada?**  
Se comprueba el hash SHA-256 del catálogo contra el manifiesto y el conteo de la colección activa; los registros incluyen fuente, revisión y hash de argumento. La nueva versión se selecciona tras completar la indexación. Esto verifica consistencia con los documentos locales guardados, no que sean las últimas revisiones disponibles en Internet.

**¿Qué mecanismo utiliza cuando no encuentra documentos relevantes?**  
La resolución de títulos, filtros y umbral vectorial restringen los candidatos. Ante falta de evidencia se informa al usuario y no se fuerza una explicación; ante fallos de generación se utiliza un extracto identificado cuando procede o se informa que no hay sinopsis. Las coincidencias documentales no validadas se distinguen de explicaciones revisadas. Estas medidas reducen el riesgo, sin eliminarlo.

## 9. Fuentes de diseño

Informe `Solemne+2+IA.pdf`, diagramas previos, catálogo verificado de 500 registros, código de V8/V9/V9.1/V12/V13, resúmenes RAGAS V13/V14 y salida de mantenimiento. Las diferencias entre planificación e implementación se consignan en [spec.md](spec.md). La plantilla docente IDSD y pauta de Solemne 3 siguen pendientes de confirmación.
