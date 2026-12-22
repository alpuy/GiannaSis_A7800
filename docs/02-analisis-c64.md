# 2. Análisis del juego de C64

## Desempaquetado

El programa principal lleva tres capas de compresión, con una intro y un menú entre ellas.
`tool/unpack.py` las ejecuta en un 6502 mínimo escrito en Python y salta las esperas de teclado:

| Fase | Empieza en | Termina en | Acción |
|---|---|---|---|
| Capa 1 | `$080C` | `$0C40` con `$01=$37` | Saltar a `$11A7` (como pulsar ESPACIO) |
| Capa 2 | `$11A7` | `$080B` con `$01=$37` | Saltar a `$08E6` |
| Capa 3 | `$08E6` | `$CA08` con `$01=$37` | Volcar los 64 KB |

Ideas reutilizables:

- Un descompresor casi nunca necesita VIC, CIA ni KERNAL. Basta con que las llamadas a ROM vuelvan
  de inmediato y que las lecturas de E/S devuelvan valores cambiantes.
- La condición de parada debe incluir el valor de `$01`. Mientras se descomprime, las mismas
  direcciones contienen otro código.

## Mapa de memoria original

| Rango | Contenido |
|---|---|
| `$02-$2F`, `$9A-$B9` | Variables en página cero |
| `$0400-$07FF` | Variables |
| `$0800-$37FF` | Código (entrada en `$0820`) y datos intercalados |
| `$3D20-$41BF` | Listas de enemigos por nivel |
| `$41C0-$5FFF` | Reproductor de música y canciones |
| `$6000-$95FF` | Niveles comprimidos |
| `$9600-$9FFF` | Más código y tablas |
| `$A080-$AAFF` | Sprites alternativos ("punk") de Giana |
| `$AB00-$ABFF` | Color de cada carácter |
| `$AC00-$BFFF` | Nivel descomprimido: 20 filas × 256 columnas, **una página por fila** |
| `$C000-$C7FF` | Juego de caracteres |
| `$C800-$CBFF` | Pantalla |
| `$CC00-$FFFF` | Sprites (punteros `$30-$FF`) |

Dos propiedades de este juego facilitaron mucho el trabajo:

- **El color depende solo del carácter** (tabla en `$AB00`), no de la posición. No hace falta emular
  la color RAM.
- **El juego consulta la pantalla para las colisiones con el suelo.** Por eso el motor conserva en
  RAM una pantalla real, y MARIA la dibuja directamente.

## Estructura de tiempo

La lógica corre en 4 interrupciones de ráster:

| Línea | Rutina | Tarea |
|---|---|---|
| `$41` | `$1217` | Marcador y efectos de bloques |
| `$59` | `$1271` | Nubes |
| `$76` | `$12F4` | Jugador y scroll |
| `$FC` | `$1361` | Enemigos y copia de registros VIC |

El motor las ejecuta seguidas, en el mismo orden, dentro de una sola NMI (rutina `logic`). La
lógica consume entre 4 000 y 5 000 ciclos por fotograma y la música unos 1 700.

## Direcciones útiles

| Dirección | Significado |
|---|---|
| `$20` | Nivel |
| `$21` | Última columna visible del mapa |
| `$14` | Petición de scroll de una columna |
| `$0404`, `$0405` | Scroll fino del campo y de las nubes |
| `$0431` | Distinto de 0 = lógica detenida |
| `$043C` | Vidas |
| `$0435-$0437` | Puntuación (BCD) |
| `$05F4-$0604` | Copia de coordenadas de sprites |
| `$0605-$060C` | Punteros de sprites |
| `$151B` | Distinto de 0 = pantalla de título |
| `$154B` | Pausa |

El carácter `$8F` (línea azul en el fondo de un foso) marca las entradas a las salas de bonus.
