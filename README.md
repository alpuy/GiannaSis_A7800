# The Great Giana Sisters: Commodore 64 → Atari 7800

Conversor que transforma **tu propia copia** del disco de C64 en un cartucho de Atari 7800.
La lógica, los niveles, los enemigos y la música son los del original: el código 6502 se reubica
y se ejecuta de forma nativa. Lo que se reemplaza es el hardware (VIC-II, SID y CIA pasan a
MARIA, POKEY y RIOT).

El repositorio **no contiene código, gráficos ni música del juego**. Solo incluye el motor nuevo,
las tablas de reubicación y las herramientas.

## Uso

Solo hace falta Python 3 (sin dependencias). Tarda unos 5 segundos.

```bash
python3 tool/giana7800.py juego.zip giana.a78
```

Acepta `.zip`, `.d64` o `.prg`. Con `--pal` genera la versión para consolas PAL.

Está hecho para una edición concreta del disco: la que trae el programa principal de 37 590 bytes,
con intro y menú de trucos. Con otra edición el conversor se detiene o falla. El SHA-1 del
resultado NTSC esperado es `a8d72f5f0bb1c6e67f2107138b6246534677bce1`.

## Requisitos del cartucho o emulador

| Elemento | Valor |
|---|---|
| Mapper | SuperGame de 128 KB |
| RAM | 16 KB en `$4000-$7FFF` |
| Sonido | POKEY en `$0450` (sin él, el juego es mudo) |

## Controles

| 7800 | Acción |
|---|---|
| Palanca | Mover; arriba = saltar |
| Botón izquierdo | Disparar / empezar con 1 jugador |
| Botón derecho | Arma especial (ESPACIO en C64) |
| SELECT | Empezar con 2 jugadores |
| PAUSE | Pausa |
| RESET | Reiniciar |

Al introducir un récord: arriba/abajo cambia la letra, derecha avanza, izquierda borra y el botón confirma.

## Estado

Comprobado en un emulador propio y, de forma parcial, en MAME (título y tramos de 9 niveles en NTSC;
título e inicio del nivel 1 en PAL). **No se ha probado en una consola real.** Detalle en [docs/06-pruebas-y-errores.md](docs/06-pruebas-y-errores.md).

Diferencias conocidas con el original:

- La lógica va al 100 % de la velocidad original. En escenas cargadas se omite algún dibujado: 49 imágenes
  por segundo de media sobre 50, y 46 en el peor nivel.
- El SID se imita con POKEY: se conservan notas, ritmo y volumen, no los timbres ni los filtros.
- El icono del diamante del marcador es amarillo, no blanco.
- Los récords no se guardan al apagar.

## Documentación

Pensada para reutilizar las técnicas con otros juegos de C64:

1. [Metodología y lista de pasos](docs/01-metodologia.md)
2. [Análisis del juego de C64](docs/02-analisis-c64.md)
3. [Memoria, bancos y reubicación del código](docs/03-memoria-y-reubicacion.md)
4. [Gráficos: de VIC-II a MARIA](docs/04-graficos-maria.md)
5. [Motor: NMI, tiempos, entrada y sonido](docs/05-motor-tiempos-sonido.md)
6. [Pruebas y errores encontrados](docs/06-pruebas-y-errores.md)

## Estructura

- `tool/`: conversor. `engine_*.json` es el motor ya ensamblado.
- `src/`: motor en ensamblador (ca65). Tras modificarlo, usa `--assemble` (requiere `cc65`).
- `test/`: emulador de 7800 para pruebas, partidas aleatorias y guiones de MAME.
