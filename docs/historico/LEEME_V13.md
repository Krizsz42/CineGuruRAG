# CineGurú V13 — Diseño Figma adaptado a Streamlit

Actualización sobre V12 (TMDB) y motor V9.1. No instalar React, Node ni Vite.

1. Detén Streamlit con Ctrl+C. En PowerShell, desde la raíz del proyecto:
   `Copy-Item app.py app_v12_backup.py` y `Copy-Item posters.py posters_v12_backup.py`.
2. Extrae este ZIP en la raíz de CineGurú, permitiendo reemplazar app.py y posters.py. Conserva assets/visual_manifest.json, assets/commons, src/, data/, chroma_db/ e iniciar_cineguru.py de V12.
3. Con .venv activo, ejecuta `python -m unittest test_v13 test_posters`.
4. Ejecuta `python iniciar_cineguru.py` e introduce tu API Key en la terminal, como antes. No la compartas.
5. Prueba la pantalla de bienvenida, «Recomiéndame películas parecidas a Project Hail Mary», el botón Ver películas similares y un filtro de comedia de 2010. En un chat nuevo, comprueba que no aparezca película en contexto hasta consultarla.

## Alcance
- Se reutiliza el fondo cinematográfico suministrado en el ZIP Figma, convertido a JPEG local.
- Tarjetas HTML/CSS: póster de hasta 190 px, fondo panorámico dinámico (TMDB backdrop_path), desenfoque 4 px y capas oscuras. Se apilan en pantallas estrechas.
- Una consulta de metadatos a TMDB por película y hasta dos imágenes; caché en RAM de 15 minutos, hasta 120 entradas. No hay archivos permanentes de TMDB. Los carteles y banners fallan independientemente. Conserva Commons revisado y portadas tipográficas de respaldo. Los fondos de películas podrían mostrar detalles de trama.
- Los botones de recomendación y de película en contexto llaman a chat_turn. Los filtros conservan filter_question y las estadísticas son reales. Fuentes y diagnóstico se conservan como controles nativos de Streamlit. No se copian los datos, puntuaciones o duraciones ficticios del prototipo React.
- Adaptación, no clon exacto: se mantienen sidebar, controles y chat_input nativos, sin las pantallas React independientes ni controles ficticios.
- Verificación: compilación Python, 21 tests con API simulada, y renderizado aislado del HTML/CSS de una tarjeta con imágenes de prueba en Chromium a 1050 y 390 px. No se ejecutó el Streamlit completo ni se llamó a TMDB con credenciales reales en este entorno. Prueba en tu PC antes de la defensa.

## Revertir
Con Streamlit detenido: `Copy-Item app_v12_backup.py app.py -Force` y `Copy-Item posters_v12_backup.py posters.py -Force`. La configuración visual conserva la de V12. El motor y el índice no se modifican.
