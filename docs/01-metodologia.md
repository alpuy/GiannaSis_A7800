# 1. Metodología para portar un juego de C64 al 7800

## Idea central

Las dos máquinas usan un 6502. Por eso conviene **conservar el código del juego y sustituir solo
el hardware**: la física, los enemigos y los niveles quedan idénticos sin tener que reescribirlos.

El juego sigue escribiendo en "registros VIC y SID", pero redirigidos a copias en RAM (*shadow*).
El motor nuevo lee esas copias en cada fotograma y programa MARIA y POKEY.

## ¿Es buen candidato?

| Pregunta | Favorable | Desfavorable |
|---|---|---|
| ¿Modo gráfico? | Caracteres multicolor | Bitmap, FLI, trucos de borde |
| ¿Sprites? | 8 o menos por pantalla, 4 colores | Multiplexor intenso |
| ¿Scroll? | Horizontal por columnas | En 8 direcciones, con color RAM compleja |
| ¿Ciclos por fotograma? | Menos de ~9 000 | Más de ~12 000 |
| ¿RAM que se modifica de verdad? | Menos de ~16 KB | Más |
| ¿Código automodificable? | Aislado | En todas partes |

La CPU del 7800 va a 1,79 MHz frente a ~1 MHz, pero MARIA la detiene mientras lee gráficos. En este
juego quedaban unos 20 000 ciclos útiles por fotograma NTSC de los 29 868 teóricos.

## Pasos

1. **Obtener la imagen limpia.** Emular el arranque hasta que el juego esté descomprimido y volcar
   los 64 KB justo antes de ejecutarlo. Si el volcado es posterior, las variables ya están sucias.
2. **Medir cobertura.** Un emulador que marque cada dirección como ejecutada, leída o escrita separa
   código, datos y variables. Conviene jugar todos los niveles, morir, terminar la partida, etc.
3. **Trazar.** Combinar la cobertura con desensamblado recursivo. La cobertura aporta los puntos de
   entrada que el trazado no ve (tablas de saltos, IRQ). Aquí bastaron **5 direcciones**.
4. **Inventariar el hardware.** Listar toda instrucción que toque `$D000-$DFFF`, `$01` y los vectores.
5. **Diseñar el mapa de memoria** antes de escribir el motor ([documento 3](03-memoria-y-reubicacion.md)).
6. **Convertir gráficos** y medir el coste de DMA con los niveles reales, antes de programar
   ([documento 4](04-graficos-maria.md)).
7. **Reubicar** el código con un programa, nunca a mano. Cada referencia sin destino es un error que
   detiene el proceso.
8. **Escribir el motor** ([documento 5](05-motor-tiempos-sonido.md)).
9. **Probar comparando** con el C64 emulado y con partidas aleatorias largas
   ([documento 6](06-pruebas-y-errores.md)).
10. **Distribuir un conversor**, no la ROM: el usuario aporta su copia.

## Qué se puede reutilizar

| Archivo | Reutilización |
|---|---|
| `tool/cpu6502.py`, `tool/dis.py` | Directa |
| `tool/trace.py`, `tool/reloc.py` | Cambiar rangos, piezas y variables |
| `tool/gfxconv.py`, `tool/conv.py` | Las ideas; las listas de caracteres son de este juego |
| `src/sound.s` | Casi directa: solo lee los registros SID en RAM |
| `src/eng.s` | Estructura de NMI, listas de tramos y sprites |
| `test/a78.c`, `test/c64/` | Directa |
