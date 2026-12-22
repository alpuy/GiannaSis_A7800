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

Ese fotograma libre tiene otro uso: si una actualización no terminó a tiempo, `DEBT` lo anota y se
recupera ahí. La velocidad medida queda entre el 90 % y el 100 % de la original.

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
3. **Formas de onda.** El ruido usa distorsión `$8x`; el resto, tono puro `$Ax`.
4. **Frecuencias sin dividir.** Se normaliza la frecuencia a una mantisa de 7 bits y un exponente. Una
   tabla de 128 recíprocos y unos desplazamientos dan el divisor.

Fórmulas:

- SID: `f = valor × 985248 / 2^24`
- POKEY de 16 bits: `f = 1789772 / (2 × (N + 7))`
- POKEY de 8 bits: `f = 63920 / (2 × (N + 1))`

Se comprobó que 196, 65 y 44 Hz pedidos dan 196, 65 y 43 Hz. En los canales de 8 bits el error crece
con la frecuencia: 440 Hz da 443 y 1 319 Hz da 1 331.

No se imitan los filtros, el ancho de pulso, la sincronía ni la modulación en anillo.
