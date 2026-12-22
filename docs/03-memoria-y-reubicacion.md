# 3. Memoria, bancos y reubicación

## Mapa del 7800

| Rango | Uso |
|---|---|
| `$40-$FF` | Página cero: juego en `$42-$6F` y `$9A-$B9`; motor en `$70-$99` y `$BA-$FF` |
| `$0140-$01FF` | Pila |
| `$1800-$1EFF` | Listas DLL, arrays por fila, copias de registros VIC y SID, récords |
| `$2200-$27FF` | Variables del juego (`$0400-$07FF` y las incrustadas en el código) |
| `$4000-$53FF` | Mapa del nivel |
| `$5400-$5BFF` | Caracteres en RAM (hay animación) |
| `$5C00-$61FF` | Pantalla, con holgura para el scroll |
| `$6200-$67FF` | Listas maestras de tramos (25 filas × 60 bytes) |
| `$6800-$7AFF` | Dos juegos de listas de visualización (25 × 96 bytes cada uno) |
| `$7B00-$7FFF` | Código crítico del motor, copiado desde el banco 3 al arrancar |
| `$8000-$BFFF` | Banco conmutable |
| `$C000-$FFFF` | Banco fijo (7) |

| Banco | Contenido |
|---|---|
| 0 | Código y sprites del juego |
| 1 | Niveles comprimidos y su descompresor |
| 2 | Música, sonido y récords |
| 3 | Arranque y 4 variantes del juego de caracteres |
| 7 | Más código y sprites; motor en `$F000-$FFFF` |

La página cero del 7800 empieza en `$40`: las direcciones `$02-$2F` del juego se desplazan sumando `$40`.

## Holey DMA: código en los huecos

MARIA lee cada línea de un gráfico en una página distinta: una zona de 8 líneas ocupa 8 páginas
consecutivas. Con *holey DMA* de 8 líneas (`H8`, bit 5 de la DLL), las lecturas con A11=1 devuelven
transparente. Así los sprites se desplazan verticalmente sin copiar datos.

Consecuencia: solo sirven para gráficos los bloques `$9000`, `$A000`, `$B000`, `$C000`, `$D000` y
`$E000` (2 KB cada uno). **Los bloques intermedios se rellenan con código.** Los de `$8000` no se
pueden usar porque el desplazamiento hacia arriba leería RAM en `$7xxx`.

Caben 510 trozos de 3 bytes × 8 líneas. Este juego usa 490, tras eliminar duplicados.

## Reubicación automática (`tool/reloc.py`)

1. `PIECES` enumera los rangos del C64 que se conservan.
2. Cada rango se parte en *átomos*: secuencias que terminan en `RTS`, `JMP` o `RTI`. Los átomos
   unidos por saltos relativos se fusionan, porque no pueden separarse.
3. Los átomos se reparten por los huecos, de mayor a menor.
4. Se corrige cada operando según el tipo de instrucción:
   - `JSR`/`JMP`: nueva posición, o una rutina del motor si está en la tabla `HOOK`.
   - Acceso absoluto: `data_map()`.
   - Página cero: `data_map()`; el resultado debe seguir en página cero.
5. Punteros construidos con `LDA #lo / STA zp / LDA #hi / STA zp+1`: se detecta el patrón.
6. Tablas de punteros: se corrigen una a una en `build.py`.

### Comprobaciones que ahorran días

El proceso se detiene si:

- una dirección no tiene destino;
- una escritura cae en ROM;
- **una pieza corta una instrucción por la mitad**. Sin esta comprobación, un rango terminado un byte
  antes produjo un cuelgue que solo aparecía tras miles de fotogramas.

### Casos especiales

| Caso | Solución |
|---|---|
| Variables entre el código | Lista `VARS`: se llevan a RAM y se inicializan al arrancar |
| Código automodificable | Convertir el byte modificado en variable o reescribir la rutina |
| `BIT $xxA9` para saltarse una instrucción | Detectar solapamientos y no tocar el operando |
| `STA tabla-1,Y` | `data_map()` prueba también con la dirección siguiente |
| Suma manual de la base de pantalla (`ADC #$C8`) | Sustituir por `ADC` de una variable: la pantalla se mueve |
| Escrituras a puertos que en el C64 solo seleccionan (`STA $DC00`) | Anularlas: machacarían la copia del joystick en RAM |
| Escrituras a color RAM | Desviarlas a ROM, donde no tienen efecto |

## Código en RAM de cartucho

Sobraban 1 280 bytes de RAM de cartucho. Ahí se ejecutan las rutinas más usadas (filas y sprites):

- Libera el banco fijo, que es el recurso más escaso.
- Permite **automodificar operandos**: `setbuf` parchea una vez por imagen las direcciones del búfer oculto y
  elimina una comprobación "¿búfer 0 o 1?" en cada fila y en cada trozo de sprite.

## Cambio de banco

- `CURB` guarda siempre el banco actual, porque el registro del mapper no se puede leer. **Se escribe
  antes en `CURB` que en `$8000`**; así una NMI intermedia restaura el valor correcto.
- El código que cambia de banco debe estar en el banco fijo.
- MARIA lee gráficos con el banco activo en ese instante. Si la música conmuta mientras se dibuja, los
  sprites del banco 0 se corrompen: la conmutación se hace durante el borrado vertical.
