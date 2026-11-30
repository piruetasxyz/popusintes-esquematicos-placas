# popusintes-esquematicos-placas

Parte de la tesis de Aarón Montoya-Moraga, en el Doctorado de Artes y Humanidades del Instituto de Estudios Avanzados de la Universidad de Santiago de Chile.

## Módulos

- [ataconso](https://github.com/piruetasxyz/ataconso): ahora en su propio repositorio.
- [chufe](./docs/chufe.md)
- [chufebu](./docs/chufebu.md)
- [diente](./docs/diente.md)
- [parla](./docs/parla.md)
- [relo](./docs/relo.md)
- [suma](https://github.com/piruetasxyz/suma): ahora en su propio repositorio.

## Desarrollo

Los esquemáticos y placas están hechos en KiCad. Para regenerar los BOM u otras exportaciones se usa un entorno virtual de Python:

```bash
python3 -m venv env
source env/bin/activate
pip install -r requirements.txt
```

`env/` está en `.gitignore`, así que hay que crearlo localmente antes de correr herramientas como `kicad-cli` o `easyeda2kicad`.

## Capturas y Bill of materials

Las capturas de esquemáticos y placas en [docs/images](./docs/images) y las tablas de Bill of materials en `docs/*.md` las genera [kicad-retrata](https://github.com/piruetasxyz/kicad-retrata) con GitHub Actions en cada push que cambia un archivo de KiCad. Los módulos y su revisión activa se configuran en [kicad-retrata.yml](./kicad-retrata.yml): para pasar un módulo a una nueva revisión basta con cambiar su `proyecto` ahí.

## Bibliotecas

Las bibliotecas de KiCad (símbolos, huellas y modelos 3D) están en [bibliotecas](./bibliotecas):

- [popusintes.pretty](./bibliotecas/popusintes.pretty) y [popusintes.3dshapes](./bibliotecas/popusintes.3dshapes): huellas propias de piruetas y sus modelos 3D. Es la fuente única: los proyectos nuevos copian sus huellas desde aquí, no desde otro proyecto.
- [byom](./bibliotecas/byom): biblioteca BYOM (símbolos, huellas y modelos 3D de terceros).
- [easyeda2kicad.kicad_sym](./bibliotecas/easyeda2kicad.kicad_sym), [easyeda2kicad.pretty](./bibliotecas/easyeda2kicad.pretty) y [easyeda2kicad.3dshapes](./bibliotecas/easyeda2kicad.3dshapes): símbolos, huellas y modelos 3D convertidos desde EasyEDA con `easyeda2kicad`.

Hay que agregar `bibliotecas` como ruta de biblioteca en KiCad (Preferencias → Administrar bibliotecas de símbolos/huellas) para que los esquemáticos y placas encuentren estas piezas.

### Huellas retiradas

Se quitaron de las bibliotecas compartidas porque producían errores en placas. Las revisiones ya hechas conservan sus propias copias, para seguir coincidiendo con lo fabricado.

| Retirada | Usar en su lugar | Problema |
| --- | --- | --- |
| `BYOM_General:POT_TH_Alps_RK09K_Single_Vertical` | `popusintes:Potenciometro_Alpha_RD901F_Vertical` | Pads 1 y 3 intercambiados: un control de volumen cableado de forma normal queda al revés. |
| `easyeda2kicad:SOD-123FL_L2.8-W1.8-LS3.7-R-RD` | `popusintes:Diodo_SOD-123FL` | Tiene el cátodo en el pad 2, pero `Device:D_Schottky` lo tiene en el pin 1: los diodos quedan montados al revés. |

### Convención de potenciómetros

Visto de frente, con las patas hacia abajo:

- Pad 1: pata izquierda, extremo antihorario.
- Pad 2: cursor.
- Pad 3: pata derecha, extremo horario.

En un control de volumen, la señal va al pad 3 y GND al pad 1. Como resistencia variable, se usan el cursor y el pad 3, para que girar en sentido horario baje la resistencia.

## Bloques reutilizables

[popusintes.kicad_blocks](./bibliotecas/popusintes.kicad_blocks) es una biblioteca de bloques de diseño (design blocks) de KiCad 10: fragmentos de circuito que se copian dentro de cada módulo, en vez de enlazarlos como hoja jerárquica compartida. Cada módulo queda con su propia copia, congelada en la versión con que se fabricó, así que cambiar un bloque no altera las revisiones ya hechas.

- [alimentacion-12v](./bibliotecas/popusintes.kicad_blocks/alimentacion-12v.kicad_block): conector eurorack 2x05 y diodos Schottky de protección contra polaridad inversa en ±12V.
- [alimentacion-12v-5v](./bibliotecas/popusintes.kicad_blocks/alimentacion-12v-5v.kicad_block): por ahora idéntico a `alimentacion-12v`; pensado para agregarle la rama de +5V.

Para usarlos:

1. Registrar la biblioteca en Preferencias → Administrar bibliotecas de bloques de diseño. La [plantilla](./plantillas/kicad/plantilla-popusintes) ya trae una tabla de proyecto (`design-block-lib-table`) que apunta a `${KIPRJMOD}/../../bibliotecas/popusintes.kicad_blocks`, válida para proyectos ubicados en `<modulo>/<modulo>-v-X-rev-Y/`.
2. En el editor de esquemáticos, abrir el panel de bloques de diseño y colocar el bloque, ya sea en línea o como hoja (_place as sheet_).
3. Para agregar o actualizar un bloque, seleccionar el circuito en un esquemático y guardarlo en la biblioteca desde el mismo panel.

Ataconso, que usaba la hoja compartida antigua, ahora está en su propio repositorio ([ataconso](https://github.com/piruetasxyz/ataconso)) y su rev-c tiene su propia copia de `fuente-alimentacion.kicad_sch` junto al proyecto. Parla y relo tienen la fuente de alimentación dibujada directamente en el esquemático.
