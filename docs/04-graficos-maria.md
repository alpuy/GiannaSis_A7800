# 4. Gráficos: de VIC-II a MARIA

## Coincidencia afortunada

Un carácter multicolor del C64 (4 píxeles de 2 bits por byte) tiene **el mismo formato** que un byte
de MARIA en 160A. Y un carácter de alta resolución equivale a 320A. No hay que convertir los
píxeles, solo reorganizar los bytes: MARIA quiere cada línea en una página, y empieza por la última.

## Fondo con modo indirecto

En modo indirecto, MARIA lee códigos de carácter de la RAM y busca su gráfico en `CHBASE`. El motor
apunta esas cabeceras a la pantalla real del juego. Cambiar un carácter en RAM cambia la imagen.

Cada cabecera indirecta (5 bytes) dibuja un **tramo** de hasta 32 caracteres con una sola paleta.
El problema se reduce a cubrir cada fila con el menor número de tramos.

### Reducir tramos: máscara de paletas

En el C64 cada carácter puede tener un color propio; en MARIA, cada tramo tiene su paleta. Asignar
una paleta fija por carácter daba demasiados tramos. La solución fue una **máscara**: un bit por cada
paleta con la que ese carácter se ve bien.

- Un carácter que no usa el color `11` se ve igual en las 5 paletas de fondo.
- Al recorrer la fila se hace `máscara_tramo AND máscara_carácter`. Si el resultado no es cero, el
  tramo continúa.
- Un carácter vacío (`$FF`) no genera tramo. Solo se salta dentro de un tramo si hay 3 o menos.

Dos transformaciones más, elegidas por nivel: en cuevas el negro pasa a ser transparente, y las
tuberías problemáticas se dibujan con un color menos. Resultado: como máximo unos 10 tramos por fila.

### Paletas

| Paleta | Contenido |
|---|---|
| 0-4 | Fondo: dos colores comunes del nivel y un tercero distinto en cada una |
| 5 | Blanco, cian y azul: nubes, diamantes, agua y zapatos de Giana |
| 6 | Giana, y texto del marcador |
| 7 | Enemigos; su color cambia en cada fotograma |

Si aparece un segundo color de enemigo se toma prestada la paleta 2, cuando el nivel no la usa.

## Scroll sin mover la pantalla

El C64 copia ~800 bytes cada 8 píxeles. Aquí **se mueve la ventana, no los datos**:

1. `SCR` (base de pantalla) avanza 1 byte.
2. Se escribe solo la columna nueva: 20 bytes.
3. El tramo izquierdo pierde un carácter; el derecho gana uno.

Con filas de 40 bytes contiguas, la columna nueva de una fila ocupa la celda que la fila siguiente
acaba de abandonar. No se pisa nada visible y solo se necesitan 256 bytes de margen.

El scroll fino solo cambia la posición horizontal de cada tramo. La columna 41, parcialmente visible,
se dibuja con un tramo de un carácter leído directamente del mapa.

Cada tramo se guarda en una **lista maestra** con posición en coordenadas del mundo. Para componer una
fila se copia la maestra sumando el desplazamiento.

### Tres niveles de actualización por fila

| Situación | Trabajo |
|---|---|
| Nada cambió | Nada; solo se corta la lista si tenía sprites |
| Scroll fino | Actualizar la posición de cada tramo |
| Avanzó una columna | Además, parchear 5 bytes: inicio del primer tramo y ancho del último |
| Cambió su estructura | Copia completa |

El fotograma en que avanza una columna es el más caro. Todo lo aplazable se saca de él: los tramos que
quedan fuera de la pantalla se borran después, de uno en uno, y las filas sucias se reconstruyen a razón de
una por imagen y **por turnos** (con prioridad fija, una fila marcada sin parar bloqueaba a las demás).

### Datos en vivo frente a listas con doble búfer

Es la trampa principal del modo indirecto: **la pantalla en RAM no tiene doble búfer, pero las listas sí.**
Un cambio en la pantalla se ve al instante; la posición fina, en el siguiente cambio de búfer.

Al avanzar un carácter, las nubes y el texto del título saltaban 8 píxeles durante un fotograma y volvían
(`+5, -3` en lugar de `+1, +1`). Solución: el juego solo *pide* la rotación (`ROTP`), y la NMI la ejecuta
justo al mostrar la lista que le corresponde (`rotate`). Lo mismo con el rebobinado del búfer (`rebcopy`)
y con el borrado de pantalla, que espera a que la imagen esté oculta (`blank`).

## Sprites

- Un sprite de 24×21 es una imagen de 12×24 en 160A: tres trozos de 3 bytes × 8 líneas, que tocan
  hasta 4 filas.
- El desplazamiento vertical se suma a la página del gráfico; el *holey DMA* oculta el resto.
- **Giana son 3 sprites superpuestos en el C64.** Se fusionan al convertir en 2 imágenes con dos
  paletas, lo que da 6 colores.
- La prioridad depende del orden en la lista: los sprites "detrás del fondo" van antes de los tramos.
- Las filas del marcador no admiten sprites, porque están en 320A.

## Presupuesto de DMA

Una línea dispone de unos 420 ciclos de MARIA para DMA.

| Elemento | Coste aproximado |
|---|---|
| Cabecera de 4 bytes | 8 |
| Cabecera de 5 bytes | 10 |
| Byte de gráfico directo | 3 |
| Carácter indirecto | 6 |

Una fila completa de fondo cuesta ~240 más las cabeceras. El máximo típico medido es 385. En unas pocas
escenas aleatorias se superó el límite en algunas líneas; ahí faltarían los últimos objetos.

## Doble búfer y transiciones

Hay dos juegos completos de listas. Al terminar uno se activa `READY`, y la siguiente NMI de borrado
vertical cambia el puntero. Al borrar la pantalla o cambiar de nivel se muestra una lista vacía
(`BLK`) hasta que el nuevo búfer está listo; sin ella se veían siluetas con los modos mezclados.

**No sirve apagar el DMA para ocultar la imagen**: sin DMA no hay DLI, y con ellas se detendrían la
música y la lógica.
