# Pertinencia contextual a dos resoluciones

**Decisión.** Mantener aislado el experimento. La pertinencia aprendida por contraste mejoró la discriminación en el mundo construido para medirla. El mismo operador funciona sobre referencias, pero cambiar la resolución alteró sus decisiones más de lo permitido en el protocolo. No se demostró invariancia ni una mejora general del motor.

[Auditoría de los seis componentes](AUDIT.md) · [Protocolo](PROTOCOL.md) · [Código](pilot.py) · [Datos por semilla](results.json)

## Qué se recuperó

El ZIP separaba fuerza y pertinencia con pesos declarados. El motor estable conserva la atención competitiva, límites de trabajo y regulación por experiencia. En la ruta asociativa faltaba comparar qué cambia al estar presente o ausente un rasgo en un mismo contexto. Las tres clases semánticas históricas se conservaron en la ruta documental.

Programamos una comparación estadística general, el filtro de evidencia, la búsqueda local de hasta cuatro condiciones, la recencia, la exploración y la apertura selectiva de hasta dos regiones. Se reutilizan los episodios, la atención, la predicción estable y el regulador del MCE. Los episodios determinan qué rasgos apoyan o contradicen una respuesta. El regulador aprende qué acceso usar. El cálculo opera sobre una vista temporal y solo el resultado observado se acredita. No hay operadores específicos de dominio. La identidad compartida por rasgos iguales y las condiciones de apertura son decisiones del adaptador.

## Medición congelada en b993325

Ocho semillas reservadas (20–27), con 256 usos por flujo completo. Medias por semilla. En el escenario de fuerza se intercambian los papeles de dos rasgos a mitad de la secuencia. La precisión equilibrada da igual peso a aciertos en positivos y negativos. Se mide en los últimos 64 usos de cada mitad. Los casos críticos combinan distractor frecuente y señal decisiva adversa. Los costes incluyen los 256 usos.

| Acceso y representación | Precisión global | Equilibrada tras aprendizaje | Críticos | Coste lógico |
|---|---:|---:|---:|---:|
| Estable, explícita | 75,2 % | 61,2 % | 20,1 % | 1 831 812 |
| Experimental, explícita | 88,7 % | 90,9 % | 86,7 % | 1 432 158 |
| Estable, referencias | 77,7 % | 66,9 % | 30,6 % | 1 317 440 |
| Experimental, referencias | 85,0 % | 82,7 % | 66,9 % | 1 127 651 |
| Experimental, opacas | 68,1 % | 49,8 % | 1,5 % | 460 213 |

La referencia conserva una ventaja sobre la opaca, pero la opaca pierde tanto la reutilización del identificador como el detalle. El control sin apertura aísla mejor la recuperación. La mejora explícita frente al predictor estable se repitió en las ocho semillas. La frecuencia del distractor se impuso en el generador. No se estimó la prevalencia de este problema en conversación.

**Invariancia.** La distancia fue de 8,2 puntos frente al máximo de 5. Donde la opaca falló y al menos una de las otras dos acertó, ambas acertaron juntas el 68,8 % (mínimo 80 %). Al invertir el rasgo decisivo cambió la respuesta en 84,0 % de las sondas explícitas y 64,1 % con referencias. Al invertir solo el distractor se mantuvo en 69,2 % y 66,0 % respectivamente (mínimo 80 %). La sensibilidad residual al distractor impide atribuirles el mismo comportamiento funcional.

**Ablaciones individuales.** Precisión equilibrada tras aprendizaje, sin volver a ajustar. Con una sola condición contextual cayó a 67,6 %. Sin filtrar irrelevancia dio 92,1 %, sin recencia 90,9 % y usando siempre pertinencia en lugar del árbitro aprendido 97,3 %. Sobre referencias, impedir la apertura redujo el resultado a 75,6 %. Solo la profundización contextual y la apertura superaron el criterio de contribución. La variante sin árbitro constituye un contraste exploratorio, no una política seleccionada para producción.

**Adaptación y transferencia.** En los 64 usos posteriores al intercambio la precisión equilibrada explícita subió de 55,0 % a 84,0 % frente al estable. En los mundos anteriores la precisión después de la primera contradicción oculta fue 69,1 % frente a 66,6 %, pero la conservación de casos válidos quedó en 81,7 % (mínimo 90 %). Ante el cambio visible obtuvo 70,6 % frente a 71,0 %. En casos locales nuevos con rasgos comunes se pasó de 58,6 % a 65,4 %, con ventaja en seis de ocho semillas. El criterio exigía siete. En transferencia estricta, con nombres, posiciones y ley renovados, la experiencia fuente dio 71,6 % frente a 70,3 % sin fuente en los primeros 64 usos, favorables solo cuatro semillas. Es adaptación temprana con realimentación, no inferencia sin ejemplos.

**Economía.** En el escenario anterior, el estable y el experimental explícitos empataron en precisión global (91,9 %) con costes de 409 975 y 475 829. Las políticas originales del piloto localizado, que generan su propia evidencia, dieron 87,3 % y 83,4 % en explícita y aprendida. El comparador estable de la tabla usa el predictor de main con el mismo registro de evidencia para todos los brazos. El registro incluye una predicción adicional común. El coste suma registro, contenido, lógica y control. No mide energía. En el flujo de fuerza las referencias experimentales pasaron de 6153 a 12 234 nodos entre usos 128 y 256. Las filas de evidencia permanecieron en 130. Se solicitaron en promedio 0,33 regiones por uso. La tabla sigue creciendo aunque se reutilicen nombres.

## Reproducción

Desde la raíz del repositorio, con Python 3.12 y pytest, ejecutar en PowerShell

```powershell
py -3.12 -m pytest -q tests experiments/referential experiments/localized experiments/invariance
py -3.12 experiments/invariance/pilot.py --check
```

La comprobación excluye tiempos y bytes variables. Para regenerar el JSON usar el mismo comando sin `--check`. El código y los criterios se mantuvieron fijos tras la medición. La siguiente decisión experimental concierne al fallo ante distractores cuando se cambia de resolución. No se integró ningún cambio al núcleo.

Validación final con 426 pruebas superadas (392 de regresión y 34 experimentales). La segunda ejecución reprodujo los resultados deterministas.
