# Continuidad del piloto categórico

Base 512c0af. Encargo delegado a Claude para revisión, implementación y ejecución en examples/category_pilot.py. El protocolo, resultados e interpretación corresponden a results/category-pilot.md y results/category-pilot.json. El piloto previo (results/sleep-pilot.md) encontró 20/20 fallos inmediatos ante inversión y sobrecoste en un uso.

Para reanudar desde la raíz del repositorio, comprobar git status, ejecutar py -3.12 examples/category_pilot.py y py -3.12 -m pytest -q. Antes de publicar, contrastar el JSON regenerado, los costes acumulados y las refutaciones con y sin señal. Una ventaja con etiquetas permutadas no demuestra equivalencia universal. No incorporar el manuscrito local.

## Verificación final

392 pruebas superadas. La reproducción independiente coincidió byte por byte con el JSON de Claude. SHA-256 del archivo con finales LF `4D3769CA615D2EF964D6153E1E5537D4E7D8E1C9D452AB0D4034C77B1D337CEA`. Véanse [resultados y controles pendientes](category-pilot.md). El control de exploración cuesta 7750 unidades en estable frente a 16541 del sueño. No atribuir el ahorro frente a deliberación a la categoría sin contrastarlo con memorizar la ruta.
