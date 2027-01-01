"""Red de leyes, paso 7: crea mapa/red.html, un solo archivo que funciona sin Internet.

  python -I scripts/r7_mapa.py

Se niega a crear el mapa si los datos no son exactamente los que Lean aprobó.
"""
import base64
import collections
import datetime
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
RED, MAPA = RAIZ / "datos/red", RAIZ / "mapa/red.html"
RECORTE = 60000                                                       # letras por artículo que se muestran (la tarifa de aduana pasa del millón)

# Agrupación propia, solo para ordenar el dibujo: no es una clasificación oficial.
MATERIAS = {
    "Constitución, Congreso y elecciones": "CPEUM LOCG REG_DIPUTADOS REG_SENADO RGIC LRART6_MDR LRART76_FRACVI LRFV_ART76 LFCPO LFRM LEBHN LDOFGG EGDF LGIPE LGPP LGSMIME LGMIME LGMDE",
    "Amparo, justicia y materia civil": "LAmp LRFIYII_ART105 LOPJF LCJPJF CCF CFPC CNPCF LGMASC LNMASCMP LOTFJA LFPCA LOTA LFDEFP LFGR LOPGJDF LFDEAPD LARCP",
    "Materia penal": "CPF CNPP LFCDO LNEP LNSIJPA LNED LGPIST LGPISDME LGPSEDMTP LGPSDMS LGMDFP LFPPIPP LFPSDMH LEI LAMN LAMNI LFPIORPI LNRD",
    "Seguridad y fuerzas armadas": "CJM CMPP LAAM LAREFAM LDEFAM LDPARM LEMEFAM LEN LGN LPF LPEAM LRAM LSINT LSN LSM LISSFAM LFAFE LFSP LGSNSP LNUF LGPSVD LOAM LOEFAM LCACSAM LCACSEFAM OGA LSNIIMSP LGPC",
    "Impuestos y presupuesto": "CFF LISIPL LADUA LCMOPFIH LCF LIF_2026 LIF_2027 LIH LISR LIVA LIEPS LFISAN LFD LIGIE_2022 LSAT LFDC LOPDC PEF_2026 PEF_2027 LFPRH LGDP LDFEFM LGCG LFRCF LTF LFMPED",
    "Banca, seguros y valores": "LACP LIC LISF LFI LMV LBM LCMM LCNBV LMEUM LGOAAC LGTOC LPAB LPDUSF LRAF LRASCAP LRITF LRSIC LSAR LSP LTFCCG LTOSF LUC LFAAR LCS LEDPDE LONF LOSHF LOBB LOBNCE LOBNOSP LOBNEFAA LRFXVIII_ART73 LFGFAGA",
    "Comercio, empresas y consumo": "CCOM LGSM LCM LFCE LFPC LFPPI LFCP LCEC LCE LIE LICAL LSRLIP LSSS LGSC LESS LPCINECDI LDCMPME LFFMAA LIISPCEN LFZEE LFIV LTPCPIMCP LFJS LGT",
    "Trabajo y seguridad social": "LFT LFTSE LRFXIIIB_ART123 LSS LISSSTE LIFNVT LIFNCT LAAT LOCFCRL",
    "Salud y asistencia": "LGS LINS LGCT LFCSQ LFCPQ LGDOCIA LGAPPCEA LGAAS LASOC",
    "Derechos, igualdad y desarrollo social": "LCNDH LGAMVLV LGDNNA LGIMH LGIPD LFPED LDPAM LGV LPPDDHP LGDS LGDLPI LINPI LIMJ LGPSACDII LVIV LDCPDCH LFFAOSC",
    "Educación, cultura y ciencia": "LGE LGES LGSCMM LGMHCTI LFLL LGB LGCDC LFCA LFC LFDA LFMZAAH LINBAL LOINAH LOIPN LOSCM LOUNAM LOUAM LOUAAAN LUACH LUEFA LGCFD LRART3_MMCE LRART5_PROF LAEM LFPPCPCIA",
    "Campo, ganadería y pesca": "LAGRA LCPRO LDRS LDSC LDSCA LEC LFSA LFSV LFVV LFPCCS LFFPMN LGPAS LOG LPO LCAAA",
    "Agua y medio ambiente": "LGEEPA LAN LGAG LGCC LGDFS LGVS LGPGIR LGEC LFRA LBOGM LVZMM LFM",
    "Energía y minería": "LBIO LGEO LCNE LEPECFE LEPEPM LMIN LPTE LSE LSH LRART27_MN LRMNYUT LRCDN LANSI",
    "Transporte, obras, territorio y telecomunicaciones": "LAERO LAC LCPAF LNCM LPUE LVGC LRSF LMTR LSPREM LSPM LOPSRM LAASSP LAPP LGBN LGAHOTDU LGMSV LRPV LEXP LGFACR LFIIEDB",
    "Administración pública y transparencia": "LOAPF LFPA LFEP LGRA LFRSP LGSNA LGTAIP LGPDPPSO LFPDPPP LGA LFAR LFREMSP LSPCAPF LPLAN LSNIEG LFEA LFCC LNETB LFRPE LFAEBSP LPERC LHHEUM LDVUMA LGCS",
    "Relaciones exteriores y migración": "LSEM LMIGRA LRPCAP LCID LSCT LATIME LCCAIF LCCBID LMCCBDC LCNP LUPDECR LNAC LGP",
}
VIEJAS = "Leyes abrogadas que todavía se citan"
NUEVAS = "Leyes nuevas, por clasificar"


def materias(vivas):
    """{materia: leyes}. Las leyes de ingresos y los presupuestos cambian de clave cada año; lo que nadie ha clasificado va aparte."""
    puestas = [i for v in MATERIAS.values() for i in v.split()]
    if rep := [k for k, v in collections.Counter(puestas).items() if v > 1]:
        raise SystemExit(f"materias repetidas: {rep}")
    nuevas = [i for i in vivas if i not in puestas]
    anuales = [i for i in nuevas if re.fullmatch(r"(?:LIF|PEF)_\d{4}", i)]
    out = {m: [i for i in v.split() if i in vivas] + (anuales if m == "Impuestos y presupuesto" else []) for m, v in MATERIAS.items()}
    out[NUEVAS] = [i for i in nuevas if i not in anuales]
    return {m: v for m, v in out.items() if v}


def lee(p):
    return json.loads(Path(p).read_text("utf-8"))


def empaca(x):
    s = x if isinstance(x, str) else json.dumps(x, ensure_ascii=False, separators=(",", ":"))
    return base64.b64encode(gzip.compress(s.encode("utf-8"), 9, mtime=0)).decode()


def huella():
    return {n: hashlib.sha256((RED / n).read_bytes()).hexdigest() for n in ("nodos.json", "remisiones.json")}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    lean = lee(RED / "reporte_lean.json")
    if lean.get("huellas") != huella():
        raise SystemExit("los datos no son los que Lean aprobó: ejecuta antes scripts/r6_lean.py")
    cat, rem = {x["id"]: x for x in lee(RED / "catalogo.json")}, lee(RED / "remisiones.json")
    citadas = collections.Counter(r["candidatos"][0].partition(".art")[0] for r in rem if r["candidatos"])
    vivas = [i for i, x in cat.items() if x["tipo"] == "ley"]
    grupos = {**materias(vivas), VIEJAS: [i for i, x in cat.items() if x["tipo"] != "ley" and citadas[i]]}
    man = lee(RAIZ / "fuentes/leyes.json")
    pdf = {x["id"]: x["sha256"][:12] for x in man["leyes"]}           # con esto la página sabe si una ley cambió después de hacer el mapa
    leyes, ix, artix, textos = [], {}, {}, {}
    for g, (_, ids) in enumerate(grupos.items()):
        for i in ids:
            x = cat[i]
            ix[i] = len(leyes)
            L = {"id": i, "n": x["nombre"], "g": g, "pub": x["publicada"], "fin": x["fin"], "mot": x["motivo_fin"], "url": x.get("url"), "ficha": x.get("ficha"), "antes": x.get("antes"), "h": pdf.get(i), "div": [], "art": []}
            if x["tipo"] == "ley":
                d, T = lee(RED / f"leyes/{i}.json"), []
                L["div"] = [[v["tipo"], v["num"], v["nombre"], v["padre"]] for v in d["divisiones"]]
                for k, a in enumerate(d["articulos"]):
                    artix[f"{i}.art{a['et']}"] = k
                    L["art"].append([a["et"], a["div"], int(a["der"]), a["pag"]])
                    ps, n = [], 0
                    for p in a["p"]:
                        if n + len(p) > RECORTE:
                            ps.append(None)
                            break
                        ps.append(p); n += len(p)
                    T.append([ps, a["notas"]])
                textos[i] = empaca(T)
            leyes.append(L)
    notas, nombres = {}, {}
    de = lambda d, s: d.setdefault(s, len(d)) if s else -1
    filas = []
    for r in rem:
        l, _, _ = r["origen"].partition(".art")
        c = (r["candidatos"] or [r["id_buscado"]])[0]
        dl, _, da = c.partition(".art") if c else ("", "", "")
        existe = bool(r["candidatos"])
        fuera = r["situacion"] == "fuera_del_alcance"
        malo = not fuera and (not existe or cat[dl]["fin"] or (da and leyes[ix[dl]]["art"][artix[c]][2]))
        est = {"comprobado": 1, "por confirmar": 2, "deducido": 3}.get(r["prueba"], 4 if fuera else 5 if malo else 0)
        # tipo de problema: 1 ley abrogada, 2 artículo derogado, 3 artículo que no está, 4 nombre de la ley
        tipo = 0 if est not in (1, 2) else 4 if fuera else 1 if cat[dl]["fin"] else 3 if not existe else 2 if malo else 4
        filas.append([ix[l], artix[r["art"]], int(r["origen"].rsplit(".p", 1)[1]) - 1, r["ini"], len(r["fragmento"]), ix[dl] if dl else -1, artix[c] if da and existe else -1,
                      est, tipo, de(notas, r["nota"]), de(nombres, r["pedido"] if not fuera else r["nombre"]), int(r["rango"])])
    casos = []
    for c in lee(RAIZ / "datos/casos.json")["casos"]:
        lugares = []
        for e in [*c["evidencia"], *c.get("lugares", [])]:
            m = re.match(r"(CPEUM|LAmp)\.art([^.]+)", e if isinstance(e, str) else "")
            if m and m.group() in artix and [ix[m[1]], artix[m.group()]] not in lugares:
                lugares.append([ix[m[1]], artix[m.group()]])
        casos.append({"id": c["id"], "t": c["titulo"], "p": c["prioridad"], "c": c["causa"], "q": c["pregunta"], "a": lugares})
    datos = {"fecha": man.get("consultado") or datetime.date.today().isoformat(), "corte": man.get("consultado"), "grupos": list(grupos), "leyes": leyes, "ref": filas, "notas": list(notas), "nombres": list(nombres),
             "casos": casos, "lean": {k: lean[k] for k in ("nodos", "parrafos", "remisiones", "clases", "comprobados", "axiomas")},
             "alteradas": sum(not x["aceptada"] for x in lee(RED / "reporte_alteraciones.json"))}
    html = (Path(__file__).with_name("plantilla_red.html")).read_text("utf-8")
    html = html.replace("/*DATOS*/", empaca(datos)).replace("<!--TEXTOS-->", "\n".join(f'<script type="text/plain" id="t-{i}">{b}</script>' for i, b in textos.items()))
    MAPA.write_text(html, "utf-8")

    # vuelve a leer lo escrito: cada cita debe caer en su lugar del texto que muestra el mapa
    h = MAPA.read_text("utf-8")
    abre = lambda b: json.loads(gzip.decompress(base64.b64decode(b)))
    D = abre(re.search(r'id="datos">([^<]+)<', h)[1])
    T = {m[1]: abre(m[2]) for m in re.finditer(r'id="t-([^"]+)">([^<]+)<', h)}
    malas = rec = 0
    for f, r in zip(D["ref"], rem, strict=True):
        p = T[D["leyes"][f[0]]["id"]][f[1]][0]
        t = p[f[2]] if f[2] < len(p) else None
        if t is None:
            rec += 1
        elif t[f[3]:f[3] + f[4]] != r["fragmento"]:
            malas += 1
    if malas:
        raise SystemExit(f"{malas} citas no coinciden con el texto del mapa")
    e = collections.Counter(f[7] for f in filas)
    assert e[1] == lean["comprobados"], "el mapa y Lean cuentan distinto"
    print(f"mapa/red.html: {MAPA.stat().st_size / 1e6:.1f} MB, {len(leyes)} leyes, {len(filas)} conexiones releídas ({rec} en texto recortado), estados {dict(e)}, {len(casos)} casos, {len(D['notas'])} notas")


if __name__ == "__main__":
    main()
