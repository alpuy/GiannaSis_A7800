# 6. Pruebas y errores encontrados

## Herramientas

| Herramienta | Uso |
|---|---|
| `test/a78.c` | Emulador de 7800 para pruebas: detecta accesos inválidos, mide DMA, pila y ciclos por dirección |
| `test/play.py` | Ejecuta un guion de teclas y guarda capturas |
| `test/soak.py` | Partidas aleatorias largas |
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
| Partidas aleatorias | 32 semillas, 680 000 fotogramas, sin cuelgues | No |
| PAL | No | Título e inicio del nivel 1 |
| Música | Notas comparadas con el C64 | Hay señal; no se ha evaluado de oído |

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

`soak.py` devuelve error si hay un cuelgue o un acceso a memoria inválido. Conviene lanzar varias semillas.
