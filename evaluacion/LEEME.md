# CineGurú — evaluación reproducible (V13)

Extrae el ZIP en la raíz de CineGurú. Solo añade la carpeta `evaluacion`; no reemplaza el motor, el catálogo ni el índice. Cierra Streamlit antes de evaluar y deja Ollama activo.

## 1. Captura piloto (desde PowerShell en la raíz)

```powershell
.\.venv\Scripts\python.exe evaluacion\capturar.py --limite 3
```

Guarda cada caso conforme termina; puedes continuar sin repetir los ya registrados.

## 2. Entorno independiente para RAGAS (una vez)

```powershell
.\.venv\Scripts\python.exe -m venv .venv-ragas
.\.venv-ragas\Scripts\python.exe -m pip install -r evaluacion\requirements-ragas.txt
ollama pull bge-m3
.\.venv-ragas\Scripts\python.exe evaluacion\puntuar.py
```

RAGAS usa Qwen 3.5 4B como juez local, BGE-M3 exclusivamente para relevancia de respuesta. No requiere claves externas. La descarga de BGE-M3 no cambia MiniLM ni los vectores del proyecto. Se fija RAGAS 0.2.15 por su interfaz documentada; no se verificó instalación real en este entorno. El juez pequeño puede devolver JSON inválido: una métrica fallida queda sin valor, nunca como cero ni como puntuación inventada. No mezclar jueces ni configuraciones en un mismo conjunto de resultados. Para un juez independiente instalado en Ollama, usar `--juez nombre:tag` en una carpeta de resultados separada (copiar allí capturas.json y config_captura.json). El piloto con el mismo LLM tiene sesgo de autoevaluación.

## 3. Evaluación completa

```powershell
.\.venv\Scripts\python.exe evaluacion\capturar.py --limite 30
.\.venv-ragas\Scripts\python.exe evaluacion\puntuar.py
```

Si hay errores transitorios, repetir el comando correspondiente con `--reintentar-errores`. Se conservan los valores exitosos. Si se cambia el motor, los casos de referencia o el juez, realizar una ejecución nueva con `--salida nombre_nuevo`.

## 4. Resultados

Compartir `evaluacion/resultados/resumen.json`, `ragas.csv`, `pruebas.csv` y `capturas.json` (no contienen claves API). `capturas.json` incluye evidencia narrativa y puede contener spoilers. `metricas_detalle.json` registra fallos por métrica. El resumen muestra media y cobertura, no debe interpretarse como precisión general de CineGurú. El promedio se calcula solo sobre puntuaciones finitas válidas. Una sinopsis ausente se contabiliza en cobertura y no se inventa una nota. La latencia corresponde a una consulta de motor (sin carga inicial de modelos ni renderizado de imágenes); la conversación incluye el turno de preparación.

## Metodología

- 15 consultas de sinopsis con referencia redactada antes de ejecutar el RAG a partir de `movies.json` (500 registros). Revisar referencias antes de la entrega. No son respuestas de un juez ni evidencia independiente de Wikipedia; comparten el corpus de origen.
- Faithfulness y Answer Relevancy usan el texto de la sinopsis realmente generada. Para fidelidad se usan los fragmentos de `synopsis_evidence` entregados al generador. No se incorporan fragmentos ajenos para mejorar puntuaciones.
- Context Precision y Context Recall usan la recuperación registrada al interceptar `Retriever.search` sin modificar su resultado. Para sinopsis, la recuperación corresponde a los primeros fragmentos de una película resuelta por título, no a una búsqueda temática libre. Por ello estas métricas no prueban el ranking semántico de recomendaciones.
- 15 casos funcionales separados: 4 factuales, 4 filtros, 3 abstenciones, 2 seguimientos y 2 recomendaciones temáticas de revisión manual. Las 13 verificaciones automáticas comprueban datos, cantidad, filtros o resolución conversacional; no certifican veracidad narrativa. Para las 2 recomendaciones revisar `cards`, `recuperados` y `manual_criterion` en capturas.json. Revisar manualmente ausencia de spoilers en las 15 sinopsis también.
- No se afirma que las métricas sean valores finales hasta ejecutar en el PC. El juez de RAGAS utiliza el mismo modelo que el sistema por defecto, y sus prompts pueden fallar o ser sensibles al idioma. Complementar con revisión humana y, si hay recursos, un juez distinto.
- Limitación observada: el catálogo incluye películas animadas pero solo dos tienen etiquetas reconocidas por el filtro actual `genre_set` como animación. No se cambió el catálogo ni el motor para la evaluación.

Documentación de RAGAS: https://docs.ragas.io/en/v0.2.15/howtos/integrations/langchain/
