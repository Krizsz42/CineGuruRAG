# CineGurú V14 — experimento de prompt

Solo se modifica el prompt de `src/descriptions.py` respecto al archivo distribuido en V8. Se conserva la recuperación, el modelo, sus opciones, los cuatro fragmentos de entrada, el manejo de respuestas inválidas y la interfaz. No se modifica ChromaDB ni se reinstalan dependencias. No se usan respuestas de referencia ni nombres de películas específicos en el prompt.

Antes de extraer el ZIP, cerrar Streamlit y respaldar `src/descriptions.py` fuera de la carpeta src. Conservar `evaluacion/resultados_v13`.

Desde la raíz de CineGurú, en PowerShell:

```powershell
.\.venv\Scripts\python.exe -m unittest test_v14
.\.venv\Scripts\python.exe evaluacion\capturar.py --limite 30 --salida resultados_v14
.\.venv-ragas\Scripts\python.exe evaluacion\puntuar.py --salida resultados_v14
```

Usar una carpeta de salida nueva para que no se reutilicen las respuestas ni puntuaciones de V13. No cambiar el juez ni los embeddings de evaluación. Si una métrica falla, registrar el error; no convertirlo en cero. Para comparar V13/V14 considerar los mismos casos válidos en ambas versiones y revisar las respuestas originales. Las pruebas de este parche simulan Ollama; no demuestran una mejora de calidad real. La selección del prompt se basó en errores de la evaluación inicial, por lo que la segunda evaluación es una comparación sobre un conjunto de desarrollo, no una prueba independiente de generalización. Las recomendaciones temáticas siguen pendientes de evaluación independiente y no se modifica su ranking en este parche.
