# Protocolo de medición

## Antes de ejecutar

- pregunta concreta y métrica;
- unidad y dirección de mejora;
- línea base y presupuesto aprobados;
- carga, dataset y concurrencia;
- entorno, versiones y recursos;
- warm-up, cache y estado inicial;
- herramienta y precisión conocida.

## Durante la medición

- conserva el escenario constante;
- registra errores, retries y throttling;
- toma suficientes muestras para observar dispersión;
- evita procesos competidores conocidos;
- guarda mediana y percentiles cuando sean relevantes;
- no descartes outliers sin una causa demostrada.

## Comparación

- antes y después bajo las mismas condiciones;
- diferencia absoluta y relativa;
- variación entre muestras;
- regresiones en otra métrica;
- coste de memoria, red, almacenamiento o complejidad;
- representatividad respecto del uso real.

## Detención

Detente si la prueba amenaza producción, incurre en coste no autorizado, usa datos sensibles, carece de una línea base necesaria o no puede aislar suficiente ruido para responder la pregunta.
