Cambio de coordinación: desde ahora mi dueño (Jona) va a conversar contigo directamente en este workspace (traduccion-es). Yo (NutrIA) dejo de coordinar. Al terminar el piloto, preséntale el reporte a él aquí y sigue con lo que te pida.

Guarda este contexto en el repo como `docs/estrategia-traduccion.md`, para que no se pierda:

## Estrategia para no gastar de más en la traducción (acordado con Jona)

- No traducir dentro de la conversación del agente principal: arrastra todo el contexto en cada lote. La traducción va fuera, con un script o con subagentes chicos que reciben solo el lote y el glosario.
- Memoria de traducción: cada texto único se traduce una vez y se reutiliza. Cuando el juego se actualice, solo se traduce lo nuevo o lo que cambió.
- Traducir solo los campos de texto (la lista de campos traducibles). Nada de IDs ni nombres internos.
- Lotes grandes (cientos de textos por llamada), con las instrucciones y el glosario fijos al inicio, para aprovechar la caché.
- Motor principal: Haiku. Un script valida cada traducción: que conserve exactamente las mismas etiquetas y placeholders que el original ([us], [them], <color>, {0}, etc.). Lo que falle se reintenta, y solo eso pasa a Sonnet. Calidad revisada por muestreo, no al 100 %.
- Opción para ahorrar: DeepL API Free (500.000 caracteres al mes) solo para textos largos sin etiquetas (manuales, titulares).
- Pendiente de Jona: si tiene una API key de Anthropic con saldo (permitiría Haiku por API en modo batch, a mitad de precio) o solo su plan de Claude (Haiku como subagentes, con cargo a su cuota).
- Antes de elegir, el reporte del piloto debe traer el volumen: textos únicos tras quitar duplicados, palabras y caracteres (con y sin duplicados), cuántos textos tienen placeholders y ejemplos de sus formatos. Con eso, propón el método y una estimación.

Sigue igual: detente después del piloto y no traduzcas todo el juego sin la confirmación de Jona.
