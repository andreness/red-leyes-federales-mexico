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
RE_SECCION = re.compile(r"TRANSITORIOS? DE (?:LOS )?DECRETOS?", re.I)
RE_VIGOR = re.compile(r"entrar[aá]n?\s+en\s+vigor|inicia\w*\s+(?:su\s+)?vigencia|surtir[aá]n?\s+(?:sus\s+)?efectos", re.I)
ENCABEZADO = {"articulo", "art", "libro", "titulo", "capitulo", "seccion", "apartado", *r3.LAT}  # palabras que se guardan como etiqueta
RE_NOTA = re.compile(r"(?:Multas?|Cuotas?|Montos?|Sumas?|Derogaci[oó]n del|Adici[oó]n del|Reforma al)\b[^\n]{0,400}?DOF[ -]*\d{2}-\d{2}-\d{4}", re.I)  # notas que r3 no reconoce
RE_REFORMA = re.compile(r"(?:[ÚU]ltima Reforma|[ÚU]ltimas Reformas|Nuev[oa] \w+(?: \w+)?) (?:publicad[ao] )?DOF (\d{2})-(\d{2})-(\d{4})")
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


def centradas(L):
    """Líneas centradas en su página: la sangría de la izquierda es parecida al hueco de la derecha.

    El ancho se mide solo con renglones que empiezan en el margen; las notas de reforma van pegadas a la derecha y lo falsean.
    """
    sang = [len(l) - len(l.lstrip()) if l.strip() else 0 for _, l in L]
    izq, der = {}, {}
    for (pag, l), a in zip(L, sang):
        if l.strip():
            izq[pag] = min(izq.get(pag, 999), a)
    for (pag, l), a in zip(L, sang):
        if l.strip() and a - izq[pag] < 8:
            der[pag] = max(der.get(pag, 0), len(l.rstrip()))
    normal = sorted(der.values())[len(der) // 2] if der else 100
    out = set()
    for i, ((pag, l), s) in enumerate(zip(L, sang)):
        if l.strip():
            a, b = s - izq[pag], max(der.get(pag, 0), normal) - len(l.rstrip())
            if a >= 10 and b >= 8 and abs(a - b) <= max(10, .35 * (a + b)):
                out.add(i)
    return out


def articulos(L):
    """Como r3.una, pero sin descartar texto: lo que parece un rótulo suelto se guarda aparte en «rotulos»."""
    elegidos, _ = r3.encabezados(L)
    centro = centradas(L)
    divs, arts, pila, act, bloque, pend = [], [], [], None, [], None

    def cierra():
        nonlocal bloque, pend
        s = re.sub(r"\s+", " ", " ".join(l for _, l in bloque)).strip()
        medio = bool(bloque) and all(i in centro for i, _ in bloque)
        sangria = min((len(l) - len(l.lstrip()) for _, l in bloque if l.strip()), default=0)
        bloque = []
        if not s:
            return
        if act is not None and (r3.RE_NOTA.match(s) or RE_NOTA.match(s)):
            (act if pend is None else divs[pend])["notas"].append(s)  # después de un «Capítulo…» la nota es del capítulo, no del artículo anterior
            return
        d = r3.RE_DIV.match(s)
        if d and len(s) < 260 and not s.endswith((";", ",")) and (medio or d.group(1).isupper() or sangria >= 10 and d.group(1)[0].isupper() and len(s) < 90):
            niv = r3.NIVEL[r3.llano(d.group(1))]
            while pila and divs[pila[-1]]["nivel"] >= niv:
                pila.pop()
            divs.append({"tipo": d.group(1).capitalize(), "num": d.group(2), "nombre": d.group(3).strip(), "nivel": niv, "padre": pila[-1] if pila else -1, "notas": []})
            pila.append(len(divs) - 1)
            pend = pila[-1]
            aparta()
            return
        if pend is not None and (medio or s.isupper()) and len(s) < 260 and not divs[pend]["nombre"]:
            divs[pend]["nombre"] = s
            return
        if act is None:
            return
        rotulo = medio and act["p"] and len(s) < 200 and not re.search(r"[.;:,]$", s) and not re.match(r"\W*[Ss]e\s+deroga|\W*[Dd]eroga|[a-zñ\d]|[IVXLC]+\s?[.)\-–]|[A-Z]\s?[.)]", s)
        if act["p"] and s[:1].islower() and not re.match(r"[a-zñ]\s?[).]|[ivx]+[).]", s) and not re.search(r"[.;:]$", act["p"][-1]):
            act["p"][-1] += " " + s                                   # párrafo partido por el cambio de página
            act["cola"] = 0
        else:
            act["p"].append(s)
            act["cola"] = act["cola"] + 1 if rotulo else 0

    def aparta():
        """Los rótulos que quedaron justo antes de otro artículo o división no son texto del artículo anterior."""
        if act is not None and act["cola"]:
            n = len(act["p"]) - act["cola"]
            act["rotulos"] += act["p"][n:]
            act["p"], act["cola"] = act["p"][:n], 0

    for i, (_, l) in enumerate(L):
        if i in elegidos:
            cierra()
            aparta()
            et, fin = elegidos[i]
            pend = None
            act = {"et": et, "div": pila[-1] if pila else -1, "p": [], "notas": [], "rotulos": [], "cola": 0}
            arts.append(act)
            if l[fin:].strip(" .-–"):
                bloque = [(i, l[fin:])]
            continue
        if not l.strip():
            cierra()
            continue
        if (r3.RE_DIV.match(l) and i in centro) or (bloque and r3.RE_NOTA.match(l.strip())):
            cierra()
        bloque.append((i, l))
    cierra()
    aparta()
    return divs, arts


def derogado(a):
    t = " ".join(a["p"])
    return bool(r3.RE_DEROG.match(t)) or bool(r3.RE_DER1.match(t) and len(t) < 130 and not re.search(r"(?:^|\s)(?:[IVX]+\s*[.\-)]|[a-z]\))", t)) or (
        not t and any("erogado" in n for n in a["notas"][-1:]))


def palabras(s):
    return collections.Counter(re.findall(r"\w+", s))


def lee(pdf, clave):
    """{"id", "reforma": fecha DOF que trae el encabezado del PDF, "articulos": [{et, lugar, texto, rotulos, derogado, dof}], "transitorios": [...], "sin_lugar": n}

    sin_lugar cuenta las palabras del cuerpo que no quedaron en ningún artículo, nota, rótulo ni división.
    """
    with tempfile.TemporaryDirectory() as t:
        txt = Path(t) / "ley.txt"
        subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", str(pdf), str(txt)], check=True, capture_output=True)
        crudo = txt.read_text("utf-8")
    L = r3.lineas(crudo)
    reforma = max(("-".join(reversed(x)) for x in RE_REFORMA.findall(crudo)), default=None)
    corte = r3.corta_cuerpo(L)
    cuerpo = L[:corte]
    divs, arts = articulos(cuerpo)
    if not arts:
        raise ValueError(f"{clave}: no se encontró ningún artículo")

    def lugar(i):
        out = []
        while i >= 0:
            x = divs[i]
            out.append(f"{x['tipo']} {x['num']}" + (f", {x['nombre']}" if x["nombre"] else ""))
            i = x["padre"]
        return " / ".join(reversed(out))

    ini = min(r3.encabezados(cuerpo)[0])
    falta = palabras("\n".join(l for _, l in cuerpo[ini:]))
    falta -= palabras("\n".join([x for a in arts for x in (*a["p"], *a["notas"], *a["rotulos"])] + [" ".join([d["tipo"], d["num"], d["nombre"], *d["notas"]]) for d in divs]))
    falta = {p: n for p, n in falta.items() if len(p) > 1 and not re.match(r"\d", p) and r3.llano(p) not in ENCABEZADO}
    return {"id": clave, "reforma": reforma,
            "articulos": [{"et": a["et"], "lugar": lugar(a["div"]), "texto": "\n".join(a["p"]), "rotulos": a["rotulos"], "derogado": derogado(a), "dof": fecha_nota(a["notas"])} for a in arts],
            "transitorios": transitorios(L[corte:]),
            "sin_lugar": sum(falta.values())}
