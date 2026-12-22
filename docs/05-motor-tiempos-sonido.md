# 5. Motor: NMI, tiempos, entrada y sonido

## Tres interrupciones por fotograma

MARIA genera una NMI en las zonas de la DLL marcadas con el bit DLI:

| Fase | Momento | Acción |
|---|---|---|
| 0 | Antes de la fila 0 | Color de fondo del nivel; modo 320A para el texto |
| 1 | Tras el marcador | Modo 160A |
| 2 | Bajo la última fila | Borde negro, cambio de búfer, música, lógica y dibujo |

La fase 2 dura más que el borrado vertical, así que **la NMI se interrumpe a sí misma**: las fases 0 y
1 siguientes llegan mientras la lógica trabaja. Las variables que usan deben ser exclusivas.

## Concurrencia

El programa principal (menús, textos, carga) y la NMI comparten memoria. Reglas:

1. `BUSY` distinto de 0 impide que la NMI ejecute lógica y dibujo. Lo activa toda rutina larga del
   programa principal que use variables del motor. La música suena siempre.
2. **Ningún temporal compartido.** Las rutinas que llaman ambos lados usan variables propias o `BUSY`.
3. Los puertos de entrada se leen solo en la NMI. Los demás consultan la copia.

La regla 3 surgió de un fallo real: ambos leían el mando con el mismo temporal y aparecían
pulsaciones falsas que saltaban la pantalla de título.

## De 50 a 60 Hz

El juego original es PAL. En NTSC se omiten la lógica y la música en uno de cada 6 fotogramas, y así
conservan su velocidad y tono.

### Separar lógica y dibujo

La lógica tarda bastante menos de un fotograma, pero lógica + dibujo a veces no caben. La primera versión perdía
entonces un paso del juego (86-100 % de velocidad). Ahora:

1. Si llega una NMI y el trabajo anterior no terminó, solo suena la música y se incrementa `DEBT`.
2. Al terminar el dibujo, se ejecutan de inmediato los pasos pendientes, **sin dibujarlos**.
3. El siguiente fotograma dibuja el estado más reciente.

Se pierde alguna imagen, nunca un paso. Velocidad medida en los 33 niveles: 99,9-100,1 %.

| Versión | Velocidad media (peor) | Imágenes/s, media |
|---|---|---|
| Inicial | 96,5 % (86,1 %) | 48,3, con pasos perdidos |
| + separar lógica y dibujo | 100 % | 46,0 |
| + código en RAM y filas sin cambios | 100 % | 48,4 |
| + parcheo, borrado aplazado, scroll rápido | 100 % | 49,1 |

En PAL hay 25 líneas vacías más arriba y otra tabla de colores.

## Entrada

- Modo de dos botones: `CTLSWB=$14` y `SWCHB=0`. El estado se lee en `INPT0` (derecho) e `INPT1`
  (izquierdo), con el bit 7 activo al pulsar. `INPT4` cubre los mandos de un botón.
- El joystick se convierte al formato de `$DC00`. Las teclas se simulan devolviendo el valor que
  esperaba cada lectura de `$DC01`.

## Colisión entre sprites

El C64 usa `$D01E`. MARIA no detecta colisiones, así que `coll` compara distancias entre Giana, el
disparo y los enemigos, y compone un valor con el mismo formato.

## SID → POKEY (`src/sound.s`)

El reproductor original funciona sin cambios, pero escribe en `$1B40` (25 bytes). A 50 Hz:

1. **Envolventes por software.** El POKEY no tiene ADSR. Se calcula el volumen de cada voz con los
   tiempos nominales del SID, y con caída en tres tramos para imitar la curva exponencial.
2. **Reparto de canales.** La voz tonal más grave usa los canales 1+2 unidos (16 bits a 1,79 MHz),
   que afinan bien los graves. Las otras dos van a los canales 3 y 4 de 8 bits (reloj de 64 kHz).
3. **Formas de onda.** El ruido usa distorsión `$8x`; el resto, tono puro `$Ax`. El ruido y el triángulo se
   atenúan, porque a igual volumen suenan más flojos en el SID que una onda cuadrada del POKEY.
4. **Frecuencias sin dividir.** Se normaliza la frecuencia a una mantisa de 7 bits y un exponente. Una
   tabla de 128 recíprocos y unos desplazamientos dan el divisor.

Fórmulas:

- SID: `f = valor × 985248 / 2^24`
- POKEY de 16 bits: `f = 1789772 / (2 × (N + 7))`
- POKEY de 8 bits: `f = 63920 / (2 × (N + 1))`
- **Ruido:** el SID avanza su generador `16 × f` veces por segundo; el POKEY, `63920 / (N + 1)`. El divisor
  del ruido es, por tanto, 8 veces menor que el de un tono. Con la fórmula del tono, el viento y la
  percusión sonaban como un traqueteo grave.

- **Ruido filtrado:** el POKEY no tiene filtro paso bajo, y omitirlo cambia por completo el efecto. El
  viento que abre la música de cada nivel son dos voces de ruido a todo volumen que el SID filtra con un
  corte que sube y baja. Sin filtro era un siseo estridente de 7,7 s. Si la voz pasa por el filtro (`$D417`),
  el volumen baja a una cuarta parte, y el divisor sale del corte (`31 - $D416/8`), no del oscilador.

| Viento | Nivel frente a la música | Mediana del espectro |
|---|---|---|
| Modelo del SID | -3 dB | 532 Hz |
| Sin tener en cuenta el filtro | 0 dB | 4 361 Hz |
| Actual | -13 dB | 693 Hz |

Se deja más bajo que el modelo a propósito: el ruido de 1 bit del POKEY resulta más áspero.

Dos detalles más: hay que redondear el divisor, no truncarlo (las notas agudas salían hasta medio semitono
altas), y silenciar los tonos de menos de 30 Hz, que en el SID no se oyen.

Se comprobó que 196, 65 y 44 Hz pedidos dan 196, 65 y 43 Hz. En los canales de 8 bits el error crece
con la frecuencia: 440 Hz da 443 y 1 319 Hz da 1 331.

No se imitan los filtros, el ancho de pulso, la sincronía ni la modulación en anillo.
