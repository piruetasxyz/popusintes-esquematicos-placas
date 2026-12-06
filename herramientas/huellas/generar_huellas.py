"""Genera huellas propias de piruetas para componentes SMD: C0805, R0805, SOIC-8 y SOD-123FL.

Se escribieron para suma (diciembre 2026), para reemplazar las huellas de la biblioteca
de EasyEDA/LCSC, que no tienen licencia abierta, sin cambiar las placas ya fabricadas.

Pads: mismas posiciones y tamaños que las huellas de EasyEDA con que se fabricó suma
(son las medidas funcionales del encapsulado: el cobre no cambia). Serigrafía, capa Fab
y courtyard: dibujo propio, con estas reglas:
  - serigrafía de 0.12 mm, al menos 0.2 mm del cobre;
  - Fab: contorno del cuerpo según la hoja de datos del encapsulado, 0.1 mm;
  - courtyard: 0.25 mm por fuera de pads y serigrafía, 0.05 mm.
Los nombres de las huellas son los de EasyEDA, para que los esquemáticos que ya las usan
no tengan que cambiar.

uso:
  python3 generar_huellas.py <carpeta .pretty> <carpeta de modelos 3D> [opciones]

  <carpeta de modelos 3D> es la ruta que queda escrita en cada huella, relativa al
  proyecto de KiCad (por ejemplo bibliotecas/suma-v-0-rev-b.3dshapes). Los modelos son
  los de la biblioteca de KiCad: C_0805_2012Metric.step, R_0805_2012Metric.step,
  SOIC-8_3.9x4.9mm_P1.27mm.step y D_SOD-123F.step.

opciones:
  --solo C0805,R0805,SOIC-8,diodo   generar solo algunas (por defecto, todas)
  --diodo-nombre NOMBRE             nombre de la huella del diodo (por defecto Diodo_SOD-123FL)
  --diodo-pad1-anodo                numeración de suma rev-a, tal como se fabricó: el pad 1
                                    queda del lado del ánodo (es el error de rev-a; no usar
                                    en placas nuevas)

ejemplos (suma, desde la carpeta hardware/ de ese repositorio):
  python3 generar_huellas.py suma-v-0-rev-b/bibliotecas/suma-v-0-rev-b.pretty \
      bibliotecas/suma-v-0-rev-b.3dshapes --solo C0805,R0805,SOIC-8
  python3 generar_huellas.py suma-v-0-rev-b/bibliotecas/popusintes.pretty \
      bibliotecas/popusintes.3dshapes --solo diodo
  python3 generar_huellas.py suma-v-0-rev-a/bibliotecas/suma-v-0-rev-a.pretty \
      bibliotecas/suma-v-0-rev-a.3dshapes \
      --diodo-nombre SOD-123FL_L2.8-W1.8-LS3.7-R-RD --diodo-pad1-anodo

Después de cambiar una huella de biblioteca, actualizar_placa.py lleva el cambio a las
placas que la usan.
"""
import argparse
from pathlib import Path


def linea(x1, y1, x2, y2, capa, ancho):
    return (f'\t(fp_line (start {x1:g} {y1:g}) (end {x2:g} {y2:g})\n'
            f'\t\t(stroke (width {ancho:g}) (type solid)) (layer "{capa}"))\n')


def rect(x1, y1, x2, y2, capa, ancho):
    return (f'\t(fp_rect (start {x1:g} {y1:g}) (end {x2:g} {y2:g})\n'
            f'\t\t(stroke (width {ancho:g}) (type solid)) (fill no) (layer "{capa}"))\n')


def poly(puntos, capa, ancho):
    pts = " ".join(f"(xy {x:g} {y:g})" for x, y in puntos)
    return (f'\t(fp_poly (pts {pts})\n'
            f'\t\t(stroke (width {ancho:g}) (type solid)) (fill no) (layer "{capa}"))\n')


def pad(n, forma, x, y, ancho, alto, rot=0):
    rot_txt = f" {rot:g}" if rot else ""
    return (f'\t(pad "{n}" smd {forma} (at {x:g} {y:g}{rot_txt}) (size {ancho:g} {alto:g})\n'
            f'\t\t(layers "F.Cu" "F.Paste" "F.Mask"))\n')


def huella(nombre, descr, tags, y_ref, cuerpo, modelo, rot_modelo):
    return (f'(footprint "{nombre}"\n'
            '\t(version 20241229)\n\t(generator "piruetas")\n\t(layer "F.Cu")\n'
            f'\t(descr "{descr}")\n\t(tags "{tags}")\n'
            f'\t(property "Reference" "REF**" (at 0 {-y_ref:g} 0) (layer "F.SilkS")\n'
            '\t\t(effects (font (size 1 1) (thickness 0.15))))\n'
            f'\t(property "Value" "{nombre}" (at 0 {y_ref:g} 0) (layer "F.Fab")\n'
            '\t\t(effects (font (size 1 1) (thickness 0.15))))\n'
            '\t(attr smd)\n'
            + cuerpo +
            '\t(fp_text user "${REFERENCE}" (at 0 0 0) (layer "F.Fab")\n'
            '\t\t(effects (font (size 0.5 0.5) (thickness 0.08))))\n'
            f'\t(model "{modelo}"\n'
            '\t\t(offset (xyz 0 0 0)) (scale (xyz 1 1 1))'
            f' (rotate (xyz 0 0 {rot_modelo:g})))\n)\n')


AUTOR = "Huella propia de piruetas para suma"


def pasivo_0805(nombre, que, pad_w, pad_h, modelo):
    # cuerpo 0805: 2.0 x 1.25 mm. pads en x = +-1.0 (centro a centro 2.0 mm)
    borde_pad_x = 1.0 + pad_w / 2
    y_silk = round(pad_h / 2 + 0.2 + 0.06 + 0.005, 2)  # 0.2 mm de separación al cobre
    cx, cy = round(borde_pad_x + 0.25, 2), round(y_silk + 0.06 + 0.15, 2)
    cuerpo = (linea(-1.0, -y_silk, 1.0, -y_silk, "F.SilkS", 0.12)
              + linea(-1.0, y_silk, 1.0, y_silk, "F.SilkS", 0.12)
              + rect(-1.0, -0.625, 1.0, 0.625, "F.Fab", 0.1)
              + rect(-cx, -cy, cx, cy, "F.CrtYd", 0.05)
              + pad(1, "rect", -1.0, 0, pad_w, pad_h)
              + pad(2, "rect", 1.0, 0, pad_w, pad_h))
    descr = (f"{que} 0805 (2012 métrico). {AUTOR}: pads de {pad_w} x {pad_h} mm a 2.0 mm "
             "entre centros, iguales a los de la placa fabricada; serigrafía, Fab y courtyard propios")
    return huella(nombre, descr, f"{que.lower()} 0805", 1.65, cuerpo, modelo, 0)


def soic8(nombre, modelo):
    # cuerpo 4.9 x 3.9 mm, filas de pines arriba y abajo (eje y), pin 1 abajo a la izquierda
    xs = [-1.90, -0.63, 0.63, 1.90]  # como en la placa fabricada
    pads = "".join(pad(i + 1, "oval", x, 2.6, 0.588, 1.8) for i, x in enumerate(xs))
    pads += "".join(pad(8 - i, "oval", x, -2.6, 0.588, 1.8) for i, x in enumerate(xs))
    x_silk = 2.6
    cuerpo = (linea(-x_silk, -1.5, -x_silk, 1.5, "F.SilkS", 0.12)
              + linea(x_silk, -1.5, x_silk, 1.5, "F.SilkS", 0.12)
              # punto del pin 1, junto al pad 1 (0.3 mm del cobre)
              + '\t(fp_circle (center -2.7 2.6) (end -2.6 2.6)\n'
                '\t\t(stroke (width 0.2) (type solid)) (fill yes) (layer "F.SilkS"))\n'
              + poly([(-1.45, 1.95), (2.45, 1.95), (2.45, -1.95), (-2.45, -1.95), (-2.45, 0.95)], "F.Fab", 0.1)
              + rect(-2.95, -3.75, 2.95, 3.75, "F.CrtYd", 0.05)
              + pads)
    descr = (f"SOIC-8, cuerpo de 3.9 x 4.9 mm, paso de 1.27 mm. {AUTOR}: pads de 0.588 x 1.8 mm "
             "en filas a +-2.6 mm, iguales a los de la placa fabricada; serigrafía (con un punto junto al "
             "pin 1), Fab y courtyard propios")
    return huella(nombre, descr, "SOIC-8 TL072", 4.6, cuerpo, modelo, -90)


def sod123fl(nombre, pad_catodo_izq, modelo, nota):
    # cuerpo 2.8 x 1.8 mm. cátodo (barra) siempre a la izquierda, como en la placa fabricada
    izq, der = ("1", "2") if pad_catodo_izq else ("2", "1")
    cuerpo = (linea(-2.6, -1.1, 1.6, -1.1, "F.SilkS", 0.12)
              + linea(-2.6, 1.1, 1.6, 1.1, "F.SilkS", 0.12)
              + linea(-2.6, -1.1, -2.6, 1.1, "F.SilkS", 0.12)  # barra del cátodo
              + rect(-1.4, -0.9, 1.4, 0.9, "F.Fab", 0.1)
              + linea(-0.9, -0.9, -0.9, 0.9, "F.Fab", 0.1)
              + rect(-2.9, -1.4, 2.9, 1.4, "F.CrtYd", 0.05)
              + pad(izq, "rect", -1.59, 0, 1.48, 1.4, 180)
              + pad(der, "rect", 1.59, 0, 1.48, 1.4, 180))
    descr = (f"Diodo SOD-123FL (LCSC C169541). {AUTOR}: pads de 1.48 x 1.4 mm a +-1.59 mm, iguales "
             f"a los de la placa fabricada; serigrafía, Fab y courtyard propios, con la barra del "
             f"cátodo a la izquierda. {nota}")
    return huella(nombre, descr, "diodo schottky SOD-123FL", 2.4, cuerpo, modelo, 0)


NOTA_DIODO = {
    False: "El pad 1 (cátodo, K, como en el símbolo D de KiCad) queda del lado de la barra.",
    True: "Numeración de rev-a, tal como se fabricó: el pad 1 queda del lado del ánodo, "
          "por eso los diodos se montaron al revés (ver README).",
}


def main():
    p = argparse.ArgumentParser(description="Genera huellas propias de piruetas (C0805, R0805, SOIC-8, SOD-123FL).")
    p.add_argument("pretty", type=Path, help="carpeta .pretty donde escribir las huellas")
    p.add_argument("modelos", help="carpeta de los modelos 3D, como queda escrita en la huella")
    p.add_argument("--solo", default="C0805,R0805,SOIC-8,diodo")
    p.add_argument("--diodo-nombre", default="Diodo_SOD-123FL")
    p.add_argument("--diodo-pad1-anodo", action="store_true")
    a = p.parse_args()
    solo = set(a.solo.split(","))
    desconocidas = solo - {"C0805", "R0805", "SOIC-8", "diodo"}
    if desconocidas:
        p.error(f"no conozco: {', '.join(sorted(desconocidas))}")
    a.pretty.mkdir(parents=True, exist_ok=True)
    m = a.modelos.rstrip("/")
    huellas = {}
    if "C0805" in solo:
        huellas["C0805"] = pasivo_0805("C0805", "Condensador", 1.41, 1.35, f"{m}/C_0805_2012Metric.step")
    if "R0805" in solo:
        huellas["R0805"] = pasivo_0805("R0805", "Resistencia", 1.133, 1.377, f"{m}/R_0805_2012Metric.step")
    if "SOIC-8" in solo:
        huellas["SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL"] = soic8(
            "SOIC-8_L4.9-W3.9-P1.27-LS6.0-BL", f"{m}/SOIC-8_3.9x4.9mm_P1.27mm.step")
    if "diodo" in solo:
        huellas[a.diodo_nombre] = sod123fl(a.diodo_nombre, not a.diodo_pad1_anodo,
                                           f"{m}/D_SOD-123F.step", NOTA_DIODO[a.diodo_pad1_anodo])
    for nombre, texto in huellas.items():
        (a.pretty / f"{nombre}.kicad_mod").write_text(texto)
        print(a.pretty / f"{nombre}.kicad_mod")


if __name__ == "__main__":
    main()
