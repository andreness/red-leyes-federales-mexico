"""Convierte el PDF oficial de una ley en datos: artículos y transitorios.

Reutiliza scripts/r3_articulos.py, que ya separa las leyes de la red, y agrega lo que la red deja fuera:
los transitorios, que dicen desde cuándo aplica cada reforma.
"""
import collections
import re
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))
import r3_articulos as r3  # noqa: E402

MESES = {m: i for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(), 1)}
RE_PUB = re.compile(r"^\s*\(?Publicad[oa]s? en el (?:Diario Oficial(?: de la Federaci[oó]n)?|DOF)\D{0,20}(\d{1,2})[o°º]?\.? de ([a-záéíóú]+) del? (\d{4})", re.I)
RE_SECCION = re.compile(r"TRANSITORIOS? DE (?:LOS )?DECRETOS?")                # solo el título, en mayúsculas: «los Artículos Tercero Transitorios de los Decretos…» es texto
RE_VIGOR = re.compile(r"entrar[aá]n?\s+en\s+vigor|inicia\w*\s+(?:su\s+)?vigencia|surtir[aá]n?\s+(?:sus\s+)?efectos", re.I)
ENCABEZADO = {"articulo", "art", "libro", "titulo", "capitulo", "seccion", "apartado", *r3.LAT}  # palabras que se guardan como etiqueta
RE_REFORMA = re.compile(r"(?:[ÚU]ltima Reforma|[ÚU]ltimas Reformas|Nuev[oa] \w+(?: \w+)?) (?:publicad[ao]s? )?DOF (\d{2})-(\d{2})-(\d{4})", re.I)
RE_DOF = re.compile(r"(\d{2})-(\d{2})-(\d{4})")


def fecha_nota(notas):
    """Última fecha del DOF que la Cámara anota bajo el artículo: «Artículo reformado DOF 14-05-2026»."""
    f = ["-".join(reversed(x)) for n in notas for x in RE_DOF.findall(n)]
    return max(f) if f else None


def parrafos(L):
    out, act = [], []
    for l in [*L, ""]:
        if l.strip():
            act.append(l.strip())
        elif act:
            out.append(re.sub(r"\s+", " ", " ".join(act)))
            act = []
    return out


def transitorios(L):
    """[{publicado, titulo, texto, vigor}]: primero los de la ley original (publicado = None), luego uno por decreto."""
    L = [l for _, l in L]
    k = next((i for i, l in enumerate(L) if RE_SECCION.search(l)), len(L))
    bloques = [{"publicado": None, "titulo": "Transitorios de la ley original", "texto": parrafos(L[:k])}]
    marcas = []
    for i in range(k, len(L)):
        if (m := RE_PUB.match(L[i])) and (mes := MESES.get(r3.llano(m.group(2)))):
            ini = i                                                   # el título del decreto está justo arriba, sin líneas vacías
            while ini > k + 1 and L[ini - 1].strip():
                ini -= 1
            marcas.append((ini, i, f"{m.group(3)}-{mes:02d}-{int(m.group(1)):02d}"))
    for n, (ini, i, f) in enumerate(marcas):
        fin = marcas[n + 1][0] if n + 1 < len(marcas) else len(L)
        bloques.append({"publicado": f, "titulo": re.sub(r"\s+", " ", " ".join(L[ini:i])).strip(), "texto": parrafos(L[i + 1:fin])})
    for b in bloques:
        b["vigor"] = [p for p in b["texto"] if RE_VIGOR.search(p) and len(p) < 1500][:4]
    return [b for b in bloques if b["texto"]]


def derogado(a):
    t = " ".join(a["p"])
    return bool(r3.RE_DEROG.match(t)) or bool(r3.RE_DER1.match(t) and len(t) < 130 and not re.search(r"(?:^|\s)(?:[IVX]+\s*[.\-)]|[a-z]\))", t)) or (
        not t and any("erogado" in n for n in a["notas"][-1:]))


def palabras(s):
    return collections.Counter(re.findall(r"\w+", s))


def lee(pdf, clave):
    """{"id", "reforma": fecha DOF más reciente que trae la primera página del PDF, "articulos": [{et, lugar, texto, rotulos, derogado, dof, corte: notas sobre sentencias}], "transitorios": [...], "sin_lugar": n}

    sin_lugar cuenta las palabras del cuerpo que no quedaron en ningún artículo, nota, rótulo ni división.
    """
    with tempfile.TemporaryDirectory() as t:
        txt = Path(t) / "ley.txt"
        subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", str(pdf), str(txt)], check=True, capture_output=True)
        crudo = txt.read_text("utf-8")
    L = r3.lineas(crudo)
    reforma = max(("-".join(reversed(x)) for x in RE_REFORMA.findall(crudo.partition("\f")[0])), default=None)  # portada y encabezado: a veces uno quedó atrasado
    corte = r3.corta_cuerpo(L)
    cuerpo = L[:corte]
    divs, arts = r3.articulos(cuerpo)
    if not arts:
        raise ValueError(f"{clave}: no se encontró ningún artículo")

    def lugar(i):
        out = []
        while i >= 0:
            x = divs[i]
            out.append(f"{x['como']} {x['num']}" + (f", {x['nombre']}" if x["nombre"] else ""))
            i = x["padre"]
        return " / ".join(reversed(out))

    ini = min(r3.encabezados(cuerpo)[0])
    falta = palabras("\n".join(l for _, l in cuerpo[ini:]))
    falta -= palabras("\n".join([x for a in arts for x in (*a["p"], *a["notas"], *a["rotulos"])] + [" ".join([d["como"], d["num"], d["nombre"], *d["notas"]]) for d in divs]))
    falta = {p: n for p, n in falta.items() if len(p) > 1 and not re.match(r"\d", p) and r3.llano(p) not in ENCABEZADO}
    return {"id": clave, "reforma": reforma,
            "articulos": [{"et": a["et"], "lugar": lugar(a["div"]), "texto": "\n".join(a["p"]), "rotulos": a["rotulos"], "derogado": derogado(a), "dof": fecha_nota(a["notas"]),
                           **({"corte": c} if (c := [n for n in a["notas"] if "SCJN" in n]) else {})} for a in arts],
            "transitorios": transitorios(L[corte:]),
            "sin_lugar": sum(falta.values())}
