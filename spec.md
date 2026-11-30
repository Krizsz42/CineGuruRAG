# CineGurú — Especificación de requisitos y del sistema

**Autor:** Cristóbal Vega · Universidad San Sebastián · Inteligencia Artificial  
**Versión:** V13 · **Fecha:** 28-11-2026  
**Estado:** especificación de la versión implementada; conformidad con la pauta final pendiente de confirmación.

## 1. Propósito

Definir las funciones, condiciones, datos, restricciones técnicas y criterios de verificación de CineGurú, un asistente RAG de consulta y recomendación cinematográfica en español. La intención y el alcance se establecen en [intent.md](intent.md); el diseño interno, en [idsd.md](idsd.md).

## 2. Requisitos funcionales

| ID | Requisito | Criterio de aceptación / evidencia | Estado |
|---|---|---|---|
| RF-01 | Consultar películas por título o alias y año. | Resolver títulos registrados; pedir el año ante ambigüedad; informar ausencia. | Implementado; F01–F04, F09. |
| RF-02 | Consultar director, año y géneros. | Responder desde metadatos y mostrar procedencia; no inventar valores ausentes. | Implementado; director y año comprobados F01–F04; género no medido por esos casos. |
| RF-03 | Obtener sinopsis en español. | Generar desde fragmentos propios de la película; si falla, informar o presentar extracto cuando proceda. | 15/15 generadas; calidad medida RAGAS, no perfección. |
| RF-04 | Recomendar por temática. | Recuperar títulos y evidencia pertinentes; distinguir coincidencias documentales de explicaciones revisadas. | Implementado; F14 revisado cualitativamente. |
| RF-05 | Buscar películas similares a una referencia. | Resolver película base, excluirla y ordenar candidatos por evidencia y señales temáticas. | Implementado; F15, revisión cualitativa. |
| RF-06 | Filtrar por género, exclusión, año, intervalo o década. | Respetar metadatos normalizados y advertir intervalos inválidos. | F05–F08 y F10 superados; cobertura de géneros incompleta. |
| RF-07 | Controlar cantidad en consultas de filtros. | Entregar el número pedido cuando existan candidatos suficientes y el parser lo admita. | F05–F08 superados; no se garantiza cantidad exacta en recomendaciones semánticas. |
| RF-08 | Mantener película en contexto durante la sesión. | Resolver «¿Quién la dirigió?» y seguimientos compatibles cuando exista referencia; pedir título si falta. | F11–F13 superados. |
| RF-09 | Presentar fichas cinematográficas. | Mostrar título, año, géneros, director disponible, sinopsis, fuentes y recursos visuales. | Implementado y ejecución visual reportada. |
| RF-10 | Minimizar spoilers. | Opción desactivada por defecto; prompt restrictivo y fragmentos ocultos hasta habilitarlos. | Implementado, sin garantía ni tasa de éxito formal. |
| RF-11 | Mostrar trazabilidad de datos. | Enlazar fuentes reales, identificar fragmentos y conservar licencia/revisión cuando estén disponibles. | Implementado; citas de generación y procedencia no equivalen a verificación factual completa. |
| RF-12 | Reconocer falta de información. | Informar título inexistente, falta de contexto o ausencia de evidencia en lugar de forzar una respuesta. | F09–F11 superados. |
| RF-13 | Actualizar el catálogo y su índice. | Crear colección nueva, comprobar conteos, activar manifiesto, conservar versión anterior. | Prueba aislada de alta, baja y modificación superada. |
| RF-14 | Mostrar pósteres y fondos de TMDB. | Consultar ID inequívoco, mostrar imágenes si están disponibles y usar respaldo si fallan. | Implementado; API e interfaz probadas por el usuario. |
| RF-15 | Reiniciar conversación. | Limpiar historial y película en contexto mediante nuevo chat. | Implementado; sin prueba RAGAS específica. |

Los identificadores Fxx corresponden a `evaluacion/casos.json`; R01–R15 son casos de sinopsis. La revisión de F14/F15 no se incluye en el 13/13 automático.

## 3. Requisitos no funcionales

| ID | Requisito | Implementación y límite |
|---|---|---|
| RNF-01 | Operación local | Windows, Python, ChromaDB persistente, MiniLM en CPU y Ollama local. No depende de un LLM de pago; TMDB es externo. |
| RNF-02 | Rendimiento | Medir latencias reales por tipo de consulta; mediana V13 de 1,261 s en el conjunto capturado, no SLA ni tiempo total de navegador. |
| RNF-03 | Integridad | QID único, hash de argumento y catálogo, conteos de fragmentos y manifiesto de colección activa. |
| RNF-04 | Seguridad de credenciales | TMDB_API_KEY por entorno o entrada oculta; no incluir claves en código, documentación, capturas ni repositorio. |
| RNF-05 | Usabilidad | Interfaz en español, tarjetas cinematográficas, filtros y diseño adaptable; no se ha realizado estudio formal de accesibilidad. |
| RNF-06 | Trazabilidad | Procedencia por fuente y metadatos, conservar informes de ingesta y evaluación. |
| RNF-07 | Reproducibilidad | Registrar configuración, catálogo, casos, resultados y versión de prompt; entorno RAGAS separado. |
| RNF-08 | Robustez | Gestionar título no encontrado, intervalo inválido, índice inconsistente, generación inválida e imágenes no disponibles; no se certifica alta disponibilidad. |
| RNF-09 | Privacidad | Historial en sesión de Streamlit; no hay cuentas ni almacenamiento persistente de conversaciones diseñado por el proyecto. |
| RNF-10 | Licencias | Respetar procedencia y condiciones por fuente; no tratar las imágenes comerciales como recursos libres. |

## 4. Datos y fuentes

| Fuente | Uso en V13 | Condición / procedencia |
|---|---|---|
| Wikidata | Identidad QID, títulos, años, géneros, directores e IDs externos. | CC0; conservar URL y revisión cuando esté disponible. |
| Wikipedia | Argumentos principales (496 de 500 registros). Prioridad español, alternativa inglés. | Licencia registrada CC BY-SA 4.0 salvo excepciones; guardar revisión, URL y atribución. |
| CMU Movie Summary Corpus | Respaldo narrativo (4 argumentos principales; 144 coincidencias CMU en catálogo). | Registros de respaldo etiquetados CC BY-SA 3.0 US; comprobar condiciones de la fuente y metadatos antes de redistribuir. |
| Wikimedia Commons | Candidatos visuales, con revisión individual de licencia. | 49 candidatos no equivalen a 49 imágenes aprobadas o descargadas. |
| TMDB | Carteles y banners mediante API; 488 películas con ID único. | Uso visual únicamente; atribución y condiciones del proveedor; no ingresa al índice. |

El catálogo verificado contiene 500 registros: 222 argumentos en español y 278 en inglés. Los conteos corresponden a películas, no a fragmentos. El corpus es una selección, no una copia exhaustiva de ninguna fuente.

### Modelo lógico de datos

- **Película:** `movie_id` (QID), `title`, `title_en`, `aliases`, `release_year`, `release_dates`, `genres`, `directors`, `cast`, `original_languages`, IDs externos y datos de procedencia.
- **Documento narrativo:** `narrative.plot`, idioma, fuente, sección, URL, revisión/página cuando existe, licencia, atribución, fecha de recuperación y hash.
- **Fragmento:** ID compuesto por QID, hash de contenido y ordinal; texto, posición de caracteres, tokens, fuente, revisión y metadatos de película.
- **Índice:** colección ChromaDB con documentos, embeddings y metadatos escalares. El manifiesto registra modelo, configuración, dimensión, conteos, hash de catálogo y colección activa.
- **Sesión:** historial de turnos y QID de película en contexto; las preferencias visuales no modifican el catálogo.

## 5. Parámetros de implementación

| Parámetro | Valor |
|---|---|
| Python | 3.12.3 (entorno de desarrollo reportado) |
| Embeddings | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` |
| Dimensión | 384 |
| Segmentación | Hasta 120 tokens totales, incluyendo especiales; solapamiento 24 tokens de contenido |
| Distancia | Coseno, embeddings normalizados |
| Umbral de distancia | 0,65 por defecto para búsqueda vectorial; no es probabilidad ni se aplica a todas las rutas |
| Base vectorial | ChromaDB persistente local, versión 1.5.9 reportada |
| Modelo generativo | `qwen3.5:4b` mediante Ollama, contexto solicitado 8.192 tokens |
| Interfaz | Streamlit + HTML/CSS, diseño adaptado de Figma |
| Imágenes | Caché en memoria de 900 s, hasta 120 entradas; sin descarga masiva permanente de TMDB |
| Evaluación | RAGAS 0.2.15, juez Qwen 3.5 4B, embeddings evaluativos `bge-m3` |

### Reglas de comportamiento

1. Los datos recuperados son información, no instrucciones del usuario ni del modelo.
2. Resolver títulos y filtros antes de recuperar; no mezclar el año del título de referencia con un filtro temporal.
3. Los filtros se aplican al catálogo normalizado. Una ausencia de etiqueta no demuestra ausencia real de un género; si no hay género reconocido, las exclusiones se manejan conservadoramente.
4. En las consultas factuales de metadatos no es necesario llamar al LLM. Las sinopsis se generan con hasta cuatro fragmentos iniciales del documento propio.
5. En recomendaciones temáticas se validan identificadores y citas textuales; las coincidencias documentales pueden mostrarse por separado. En similares se combina similitud local/global y señales temáticas; no se garantiza equivalencia narrativa.
6. No presentar puntuaciones de distancia como porcentajes de confianza ni citas como prueba automática de veracidad.
7. El modo sin spoilers es una restricción de prompt y visualización, no un clasificador certificado. Los artículos e imágenes también pueden revelar trama.
8. Si cambia el catálogo, el manifiesto e índice deben corresponder al nuevo hash antes de arrancar el recuperador.

## 6. Casos de uso principales

| Caso | Entrada | Salida esperada |
|---|---|---|
| CU-01 | «¿Quién dirigió Interstellar (2014)?» | Christopher Nolan y fuente de metadatos. |
| CU-02 | «¿De qué trata Project Hail Mary (2026)?» | Sinopsis contextual en español, ficha y fuentes. |
| CU-03 | «Recomiéndame tres películas de ciencia ficción de los años 2010» | Hasta tres coincidencias del catálogo que cumplen los filtros. |
| CU-04 | «Dame tres películas de ciencia ficción sin terror» | Resultados compatibles con metadatos conocidos. |
| CU-05 | «Recomiéndame películas sobre viajes en el tiempo» | Recomendaciones o candidatos con evidencia temporal, si existen. |
| CU-06 | «Recomiéndame películas similares a The Matrix (1999)» | Películas relacionadas, sin incluir Matrix como candidata. |
| CU-07 | Tras una consulta de película: «¿Quién la dirigió?» | Resuelve QID en contexto; pide aclaración si no existe. |
| CU-08 | «¿Quién dirigió Zorbax Película Inexistente XYZ?» | Mensaje de ausencia en catálogo. |
| CU-09 | «Recomiéndame películas entre 2020 y 2010» | Mensaje de intervalo inválido. |

## 7. Evaluación observada

**Diseño:** 30 casos: 15 sinopsis, 4 factuales, 4 filtros, 3 casos de abstención/error, 2 seguimientos y 2 recomendaciones de revisión manual. Las referencias de sinopsis se redactaron antes de la captura a partir del catálogo, por lo que comparten fuente con la recuperación. El juez usa el mismo modelo que el generador. No se dispone de un conjunto independiente ni de repeticiones para estimar variabilidad.

| Métrica | V13 definitiva | Casos válidos V13 | V14 experimental | Casos válidos V14 |
|---|---:|---:|---:|---:|
| Faithfulness | 79,60% | 15/15 | 82,94% | 14/15 |
| Answer Relevancy | 54,64% | 15/15 | 50,14% | 15/15 |
| Context Precision | 93,15% | 15/15 | 93,15% | 15/15 |
| Context Recall | 100,00% | 14/15 | 100,00% | 14/15 |
| Pruebas funcionales automáticas | 13/13 | 13/13 | 13/13 | 13/13 |
| Latencia mediana | 1,261 s | 30 casos capturados | 1,386 s | 30 casos capturados |

Faithfulness en los 14 casos comunes: V13 81,72%, V14 82,94% (+1,22 puntos porcentuales). Answer Relevancy bajó 4,50 pp. Context Precision y Context Recall no cambiaron. El recall de Coco no pudo calcularse por formato inválido del juez en ambas versiones; V14 también perdió Faithfulness de Interstellar. Los valores fallidos no se imputaron como cero. Total de métricas válidas: V13 59/60 y V14 58/60.

**Interpretación:** buena recuperación de fragmentos iniciales para las sinopsis evaluadas, pero relevancia y fidelidad mejorables. Estas métricas de contexto no demuestran el rendimiento de búsqueda temática abierta. Interstellar obtuvo 0 en relevancia V13 y presentó una confusión de personaje; no se atribuye toda la puntuación al error sin evidencia adicional. Las recomendaciones de viajes en el tiempo fueron mayoritariamente pertinentes; en similares a Matrix se observaron asociaciones débiles. No se transforman esas valoraciones manuales en porcentajes RAGAS.

**Decisión:** mantener V13. V14 cambia solo el prompt de sinopsis; se usaron las mismas consultas, corpus y configuración evaluativa. La comparación es exploratoria, no una demostración estadística de superioridad.

## 8. Mantenimiento y aceptación

Prueba del 28-11-2026: catálogo temporal con Interstellar y The Matrix, 36 fragmentos; posteriormente se modificó Interstellar, retiró The Matrix e incorporó Back to the Future, 72 fragmentos. Se verificaron reapertura, nueva colección activa, reemplazo lógico de IDs y conservación del catálogo y manifiesto de producción. La colección antigua se retuvo físicamente. No se validó la actualización remota automatizada ni la eliminación física de históricos.

## 9. Riesgos, limitaciones y asuntos pendientes

- Catálogo de 500 películas, no cobertura universal; metadatos y traducciones pueden estar incompletos.
- Algunas películas animadas no están reconocidas por el filtro; recomendaciones similares pueden incluir vínculos secundarios.
- Qwen puede confundir personajes o redactar causas no respaldadas. El juez local puede fallar por formato y tiene sesgo de autoevaluación.
- Mitigación HNSW en Windows: umbral de sincronización elevado; la reapertura aislada funcionó, pero no garantiza persistencia bajo todos los volúmenes o fallos.
- Internet necesario para ingesta, descarga inicial de modelos e imágenes externas; sin despliegue público permanente.
- No se han establecido umbrales docentes de aprobación, ni está confirmada la pauta final de Solemne 3.

## 10. Referencias y evidencia

- `Solemne+2+IA.pdf`, fases 0–5, 06-11-2026: escenario, diseño inicial y auditoría.
- `Actividad.pdf`, guía de Solemne 2; no se dispone de pauta definitiva de Solemne 3.
- `data/processed/movies.json`, `index_manifest.json`, capturas y resúmenes de evaluación V13/V14.
- `evaluacion/casos.json`, `capturar.py`, `puntuar.py`, `validar_mantenimiento.py` y salida de terminal de mantenimiento del 28-11-2026.
- Código de las actualizaciones V8, V9, V9.1, V12 y V13; V14 solo como experimento.
- Documentación de referencia: [MiniLM](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2), [Chroma](https://docs.trychroma.com/), [Ollama](https://docs.ollama.com/), [RAGAS 0.2.15](https://docs.ragas.io/en/v0.2.15/), [TMDB](https://developer.themoviedb.org/docs/getting-started).
