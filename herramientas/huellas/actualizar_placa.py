"""Lleva a una placa los cambios de dibujo de sus huellas de biblioteca.

Reemplaza en el .kicad_pcb el dibujo (fp_line/arc/circle/rect/poly, fp_text user) y la
descripción (descr, tags) de las huellas indicadas por los de su archivo .kicad_mod.
No toca pads, campos (property), posición, modelos 3D ni nada fuera de esas huellas,
y antes de cambiar una huella comprueba que sus pads sean iguales a los de la
biblioteca: si no lo son, se detiene sin escribir nada.

Sirve para actualizar la serigrafía de placas ya fabricadas sin tocar el cobre. Edita
el texto del archivo en vez de abrirlo y guardarlo con KiCad, porque guardar con KiCad
reordena partes de la placa que no tienen que ver con las huellas.

uso:
  python3 actualizar_placa.py <placa.kicad_pcb> <biblioteca:huella=archivo.kicad_mod> ...

ejemplo (suma rev-b, desde la carpeta hardware/suma-v-0-rev-b de ese repositorio):
  python3 actualizar_placa.py suma-v-0-rev-b.kicad_pcb \
      "suma-v-0-rev-b:C0805=bibliotecas/suma-v-0-rev-b.pretty/C0805.kicad_mod" \
      "popusintes:Diodo_SOD-123FL=bibliotecas/popusintes.pretty/Diodo_SOD-123FL.kicad_mod"

Conviene comparar después los gerbers de cobre, pasta, máscara y taladros con los de
antes (kicad-cli pcb export gerbers / drill): tienen que quedar idénticos.
"""
import re
import sys
import uuid

GRAFICOS = ("fp_line", "fp_arc", "fp_circle", "fp_rect", "fp_poly", "fp_text")


def fin_de_bloque(t, i):
    """t[i] == '(': devuelve el índice justo después del ')' que lo cierra (respeta comillas)."""
    nivel, en_comillas = 0, False
    while True:
        c = t[i]
        if en_comillas:
            if c == "\\":
                i += 1
            elif c == '"':
                en_comillas = False
        elif c == '"':
            en_comillas = True
        elif c == "(":
            nivel += 1
        elif c == ")":
            nivel -= 1
            if nivel == 0:
                return i + 1
        i += 1


def hijos(t, ini, fin):
    """bloques hijos directos del bloque t[ini:fin], como (inicio, fin, nombre)."""
    i, res, en_comillas = ini + 1, [], False
    while i < fin - 1:
        c = t[i]
        if en_comillas:
            if c == "\\":
                i += 1
            elif c == '"':
                en_comillas = False
        elif c == '"':
            en_comillas = True
        elif c == "(":
            k = fin_de_bloque(t, i)
            res.append((i, k, re.match(r"\(([\w.]+)", t[i:]).group(1)))
            i = k
            continue
        i += 1
    return res


def graficos_de_biblioteca(ruta):
    t = open(ruta).read()
    ini = t.index("(footprint")
    fin = fin_de_bloque(t, ini)
    items = [t[a:b] for a, b, n in hijos(t, ini, fin) if n in GRAFICOS]
    descr = re.search(r'\(descr "((?:[^"\\]|\\.)*)"\)', t).group(1)
    tags = re.search(r'\(tags "((?:[^"\\]|\\.)*)"\)', t).group(1)
    pads = sorted(re.sub(r"\s+", " ", t[a:b]) for a, b, n in hijos(t, ini, fin) if n == "pad")
    return items, descr, tags, pads


def normalizar_pad(s):
    """solo lo que define el cobre: número, tipo, forma, posición relativa y tamaño."""
    num = re.match(r'\(pad "([^"]+)" (\w+) (\w+)', s).groups()
    at = re.search(r"\(at ([-\d.]+) ([-\d.]+)", s).groups()
    size = re.search(r"\(size ([-\d.]+) ([-\d.]+)\)", s).groups()
    return (num, tuple(map(float, at)), tuple(map(float, size)))


if len(sys.argv) < 3:
    sys.exit(__doc__)
placa = sys.argv[1]
biblioteca = dict(a.split("=", 1) for a in sys.argv[2:])
t = open(placa).read()
partes, pos, cambiadas = [], 0, []
for m in re.finditer(r'\n\t\(footprint "([^"]+)"', t):
    lib_id = m.group(1)
    if lib_id not in biblioteca:
        continue
    ini = m.start() + 2  # salta "\n\t": ini queda en el "(" de la huella
    fin = fin_de_bloque(t, ini)
    items, descr, tags, pads_lib = graficos_de_biblioteca(biblioteca[lib_id])
    bloque = t[ini:fin]
    h = hijos(t, ini, fin)
    # los pads de la placa deben coincidir con los de la biblioteca
    pads_placa = sorted(normalizar_pad(re.sub(r"\s+", " ", t[a:b])) for a, b, n in h if n == "pad")
    assert pads_placa == sorted(map(normalizar_pad, pads_lib)), (lib_id, pads_placa, pads_lib)
    rot = re.match(r"\(at [-\d.]+ [-\d.]+(?: ([-\d.]+))?\)", next(t[a:b] for a, b, n in h if n == "at")).group(1) or "0"
    # armar el bloque nuevo: sacar los gráficos viejos, poner los nuevos antes del primer pad
    nuevo, cursor, puestos = [], ini, False
    for a, b, n in h:
        if n in GRAFICOS:
            nuevo.append(t[cursor:a])
            cursor = b
            # comerse el salto de línea y la indentación que seguía al gráfico borrado
            while cursor < fin and t[cursor] in "\n\t":
                cursor += 1
            continue
        if n == "pad" and not puestos:
            nuevo.append(t[cursor:a])
            for it in items:
                if it.startswith("(fp_text"):
                    it = re.sub(r"\(at ([-\d.]+) ([-\d.]+) [-\d.]+\)", rf"(at \1 \2 {rot})", it)
                # uuid nuevo para cada gráfico, como hace KiCad
                it = it[:-1].rstrip() + f' (uuid "{uuid.uuid4()}"))'
                nuevo.append(it.replace("\n\t", "\n\t\t") + "\n\t\t")
            cursor = a
            puestos = True
    nuevo.append(t[cursor:fin])
    bloque = "".join(nuevo)
    if "\n\t\t(descr " in bloque:
        bloque = re.sub(r'\(descr "(?:[^"\\]|\\.)*"\)', f'(descr "{descr}")', bloque, count=1)
    else:
        # sin descripción (las de EasyEDA no tenían): va después de (at ...), como la pone KiCad
        bloque = re.sub(r"(\n\t\t\(at [^)]*\))", lambda m: m.group(1) + f'\n\t\t(descr "{descr}")', bloque, count=1)
    if "(tags " in bloque:
        bloque = re.sub(r'\(tags "(?:[^"\\]|\\.)*"\)', f'(tags "{tags}")', bloque, count=1)
    else:
        bloque = bloque.replace(f'(descr "{descr}")', f'(descr "{descr}")\n\t\t(tags "{tags}")', 1)
    partes += [t[pos:ini], bloque]
    pos = fin
    ref = re.search(r'\(property "Reference" "([^"]+)"', bloque).group(1)
    cambiadas.append(f"{ref} ({lib_id})")
partes.append(t[pos:])
open(placa, "w").write("".join(partes))
print(len(cambiadas), "huellas:", ", ".join(cambiadas))
