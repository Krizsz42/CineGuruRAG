# CineGurú — Intención del proyecto

**Autor:** Cristóbal Vega  
**Institución:** Universidad San Sebastián · Ingeniería Civil Informática  
**Asignatura:** Inteligencia Artificial  
**Versión del producto:** V13 (seleccionada para la defensa)  
**Fecha:** 28 de noviembre de 2026

## 1. Contexto y problema

Encontrar películas que coincidan con una idea narrativa requiere consultar distintas páginas, comparar argumentos y aplicar filtros de forma manual. Las búsquedas tradicionales por título, género o palabras clave pueden no interpretar adecuadamente solicitudes como «películas sobre viajes en el tiempo que no sean de terror» o «películas parecidas a Interstellar».

Un chatbot general puede responder a estas preguntas, pero su conocimiento no necesariamente corresponde a un catálogo controlado ni permite rastrear la evidencia de cada respuesta. CineGurú propone integrar recuperación documental y generación de lenguaje natural en un asistente cinematográfico local.

## 2. Intención

Desarrollar un sistema de consulta y recomendación de películas en español mediante RAG (Retrieval-Augmented Generation), capaz de recuperar información de una colección cinematográfica indexada y presentar respuestas contextualizadas con fuentes identificables.

El objetivo no es reproducir un servicio comercial de streaming ni entrenar un modelo desde cero. El aporte del proyecto es combinar preparación de datos, embeddings, recuperación semántica, filtros, generación local y evaluación en un prototipo funcional y demostrable.

## 3. Usuarios y necesidades

| Usuario | Necesidad |
|---|---|
| Persona que busca una película | Descubrir títulos a partir de una temática o preferencia expresada naturalmente. |
| Persona que conoce un título | Consultar argumento, director, género o año, y encontrar películas relacionadas. |
| Persona que desea evitar spoilers | Consultar la premisa inicial con menor exposición a detalles de la trama. |
| Responsable del sistema | Mantener un catálogo trazable, reconstruir su índice y evaluar los resultados. |

## 4. Objetivos específicos

1. Construir una colección depurada de películas con identificadores, metadatos, argumentos y procedencia.
2. Segmentar los argumentos y generar representaciones vectoriales multilingües para recuperar información pertinente.
3. Implementar consultas factuales, recomendaciones temáticas, películas similares y filtros por género, año, década y cantidad.
4. Generar respuestas en español a partir de la evidencia recuperada, evitando inventar datos cuando no hay información suficiente.
5. Diseñar una interfaz conversacional con fichas, imágenes, fuentes y contexto de película durante la sesión.
6. Evaluar la recuperación, la generación y el comportamiento funcional mediante RAGAS y revisión manual; validar la reconstrucción del índice frente a cambios.

## 5. Alcance de la entrega

**Incluido:** catálogo local de 500 películas y 4.346 fragmentos, MiniLM multilingüe, ChromaDB, Qwen 3.5 4B mediante Ollama, interfaz Streamlit adaptada de Figma, metadatos de Wikidata, argumentos de Wikipedia y respaldo CMU, recursos visuales TMDB y Commons, gestión de contexto por sesión, modo de spoilers, pruebas y mantenimiento controlado.

**Fuera del alcance:** cobertura universal del cine, cuentas de usuario, personalización persistente, reproducción de películas, datos de plataformas de streaming, alojamiento público permanente, actualización remota programada y garantía absoluta de veracidad o ausencia de spoilers. La inferencia y la búsqueda son locales; las imágenes de TMDB requieren Internet y una clave válida.

## 6. Criterios de éxito y estado

| Criterio | Evidencia al cierre |
|---|---|
| Catálogo local e índice utilizables | 500 películas y 4.346 fragmentos; dimensión 384. |
| Consultas y restricciones verificables | 13/13 comprobaciones funcionales automáticas de metadatos, filtros, abstención y seguimiento. |
| Generación contextual evaluable | 15/15 sinopsis generadas, cuatro métricas RAGAS registradas con su cobertura. |
| Recomendaciones fundamentadas | Dos casos revisados cualitativamente; se observaron coincidencias débiles que requieren mejora. |
| Mantenimiento del índice | Alta, baja, modificación y reapertura comprobadas en un catálogo temporal. |
| Interfaz utilizable | Prototipo Streamlit con tarjetas, pósteres, fondos y enlaces de procedencia; ejecución local reportada. |

Las métricas no constituyen umbrales docentes de aprobación. Son evidencia del comportamiento observado en un conjunto acotado de pruebas.

## 7. Decisión final

Se conserva V13 porque la variante V14 del prompt no mostró una mejora general: aumentó ligeramente la fidelidad en los casos comparables, pero disminuyó la relevancia y aumentó la latencia mediana observada. No se alteran los embeddings ni el índice para esta comparación.

## 8. Trazabilidad

La intención mantiene el escenario del informe **Solemne 2 IA**, del 6 de noviembre de 2026 (fases 0–5), y actualiza su alcance según la implementación. La pauta definitiva de Solemne 3 no está disponible. Ver [spec.md](spec.md), [idsd.md](idsd.md) y [README.md](README.md) para requisitos, diseño y operación.
