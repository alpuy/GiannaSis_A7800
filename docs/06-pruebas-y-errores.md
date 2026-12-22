# 6. Pruebas y errores encontrados

## Herramientas

| Herramienta | Uso |
|---|---|
| `test/a78.c` | Emulador de 7800 para pruebas: detecta accesos inválidos, mide DMA, pila y ciclos por dirección |
| `test/play.py` | Ejecuta un guion de teclas y guarda capturas |
| `test/soak.py` | Partidas aleatorias largas |
| `test/speed.py` | Velocidad de la lógica e imágenes por segundo, nivel por nivel |
| `test/profile.py` | Ciclos por rutina |
| `test/listcheck.py` | Contrasta cada lista de dibujo con la pantalla: celdas ausentes, erróneas o con mala paleta |
| `test/soundcheck.py` | Contrasta lo que emite el POKEY con lo que se pidió al SID |
| `test/c64/` | Emulador de C64 con cobertura de ejecución |
| `test/mame/run.sh` | Comprobación independiente en MAME, con capturas y WAV |

MAME necesita una BIOS; `mkbios.py` genera una mínima propia que solo salta al cartucho.

Un emulador propio cuesta unas 150 líneas y ofrece lo que MAME no da en modo automático: parar en el
primer acceso inválido con las últimas 4 096 instrucciones, traducidas a direcciones del C64.
Pero **comparte los malentendidos de quien lo escribe**: MAME sirve de segunda opinión.

## Qué se ha comprobado

| Prueba | Emulador propio | MAME |
|---|---|---|
| Título con scroll continuo | Sí | Sí |
| Niveles 1 a 32 | Sí, recorridos con invulnerabilidad | Nivel 1 casi entero; primeros segundos de 4, 7, 12, 14, 22, 25, 28 y 33 |
| Sala de bonus y retorno | Sí, nivel 5 | No |
| Jefe y salida | Sí, nivel 4 | No |
| Nivel 33 y mensaje final | Sí | No |
| Dos jugadores, pausa, récords | Sí | No |
| Partidas aleatorias | 100 000 fotogramas en la versión actual, sin cuelgues | No |
| Listas de dibujo | 39 480 imágenes en 33 niveles, 0 errores | No |
| PAL | No | Título e inicio del nivel 1 |
| Música | Tono de cada canal contrastado con el SID | Hay señal; no se ha evaluado de oído |

**Falta probarlo en una consola real.**

## Errores y lecciones

| Síntoma | Causa | Lección |
|---|---|---|
| Cuelgue tras miles de fotogramas | Una pieza reubicada cortaba un salto | Validar los límites de todas las piezas; hacer pruebas aleatorias largas |
| El título se saltaba solo | Temporal compartido entre el programa y la NMI | Leer la entrada en un único sitio |
| El título se detenía a los 2 segundos | Una Giana invisible caía y "moría"; en C64 se apoyaba por azar en los textos | El original depende de casualidades de su mapa de memoria |
| Nubes que desaparecían | El refresco lento empezaba en la fila 1 y no en la 5 | Revisar los valores iniciales de los índices circulares |
| Siluetas amarillas al entrar en un nivel | Se veía el búfer antiguo con datos nuevos | Mostrar una lista vacía durante las transiciones |
| Pantalla negra al arrancar | El código cambiaba el banco en el que se ejecutaba | Conmutar solo desde el banco fijo |
| Conclusión falsa: "23 % de fotogramas perdidos" | Se medía `BUSY` en un punto arbitrario | Contar ejecuciones reales de la lógica |
| Una optimización "sin efecto" | El ensamblado fallaba y se probaba la ROM antigua | Encadenar pruebas al éxito del build |
| Texto y nubes temblando | La pantalla en vivo cambiaba antes que la lista | Sincronizar los datos en vivo con el cambio de búfer |
| Traqueteo en vez de viento | Ruido convertido con la fórmula del tono | Cada forma de onda tiene su propia fórmula |
| Siseo fuerte al empezar cada nivel | Se ignoraba el filtro del SID | Comprobar `$D415-$D418`, no solo las tres voces |
| Pitido tras ciertos ruidos | La marca de "caché no válida" podía coincidir con una nota real | Usar una marca imposible, no una improbable |
| Botón que a veces no respondía en el título | El juego escribía en `$DC00` y borraba la copia del joystick | Revisar también las escrituras a E/S, no solo las lecturas |
| Columna derecha con caracteres ajenos al final del nivel | Columna de mundo de 8 bits desbordada | Probar el último tramo de cada nivel |
| Hueco de un fotograma al morir | El borrado empezaba antes de ocultar la imagen | Esperar a la siguiente NMI |
| Reubicación incompleta tras limpiar código | Se borró una línea con dos sentencias | Comparar la ROM byte a byte después de refactorizar |

## Receta de regresión

```bash
cd test && gcc -O2 -shared -fPIC a78.c -o liba78.so
```

```bash
python3 ../tool/giana7800.py juego.zip giana.a78 --symbols giana.json
```

```bash
python3 soak.py giana.a78 giana.json 1 20000
```

```bash
python3 listcheck.py giana.a78 giana.json && python3 speed.py giana.a78 giana.json
```

`soak.py` devuelve error si hay un cuelgue o un acceso a memoria inválido. Conviene lanzar varias semillas.
