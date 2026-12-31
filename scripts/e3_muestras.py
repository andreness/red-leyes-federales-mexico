"""Etapa 3: escribe revision/muestra.html para revisar a mano 100 citas y 20 artículos.

Cada tarjeta es una cita completa, con todos sus destinos y el límite aplicado.
Se conservan las citas del primer sorteo (revision/primera_revision.json, una
fila por destino) y se completan con otras al azar hasta 100. Las respuestas ya
dadas se conservan solo si la cita tiene un único destino: en las demás, la
página anterior no los enseñaba todos.
"""
import collections
import html
import json
import random
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SEMILLA = 1917
e = html.escape


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    nodos = json.loads((RAIZ / "datos/nodos.json").read_text("utf-8"))["nodos"]
    citas = json.loads((RAIZ / "datos/citas.json").read_text("utf-8"))["citas"]
    previa = json.loads((RAIZ / "revision/primera_revision.json").read_text("utf-8"))
    N = {n["id"]: n for n in nodos}
    hijos = collections.defaultdict(list)
    for n in nodos:
        hijos[n["padre"]].append(n)

    def parrafos(i):
        n = N[i]
        return [n] if n["tipo"] == "párrafo" else [p for h in hijos[i] for p in parrafos(h["id"])]

    def texto(i, tope=1200):
        t = "\n".join(p.get("marcador", "") + p["texto"] for p in parrafos(i))
        return e(t[:tope] + (" […]" if len(t) > tope else "")) or "(sin texto)"

    def destino(d):
        if d["candidatos"]:
            varios = len(d["candidatos"]) > 1
            return ("<p class=av>El texto no permite saber cuál de estos es:</p>" if varios else "") + "".join(
                f"<details><summary><code>{e(c)}</code>{' · derogado' if N[c].get('derogado') else ''}</summary><pre>{texto(c)}</pre></details>" for c in d["candidatos"])
        if d["situacion"] == "fuera_del_alcance":
            return f"<p>{e(d['ruta'])} — fuera del alcance: {e(d['ley_citada'] or '')}</p>"
        return f"<p class=av>{e(d['ruta'])} — no existe hoy. Existe hasta: <code>{e(d['existe_hasta'] or 'nada')}</code></p>"

    az = random.Random(SEMILLA)
    disp = [c for c in citas if c["clase"] == "disposición"]
    por_lugar = {(c["origen"], c["ini"]): c for c in disp}
    m100, resp = [], {}
    for q in previa["muestra"]:
        c = por_lugar[q["origen"], q["ini"]]
        if c not in m100:
            m100.append(c)
        if len(c["destinos"]) == 1 and c["destinos"][0]["candidatos"] == q["candidatos"] and q.get("v") == "si":
            resp[c["origen"] + "@" + str(c["ini"])] = {"v": "si"}
    m100 += az.sample([c for c in disp if c not in m100], 100 - len(m100))
    m100.sort(key=lambda c: c["id"])
    m20 = previa["articulos"]
    por_origen = collections.defaultdict(list)
    for c in citas:
        por_origen[c["origen"]].append(c)

    A = []
    for k, c in enumerate(m100, 1):
        t, n = N[c["origen"]]["texto"], len(c["destinos"])
        lim = "".join(f"<p><b>Límite:</b> {e(x)}</p>" for x in c["limites"] if not x.startswith("uno"))
        A.append(f"""<article data-id="{e(c['origen'])}@{c['ini']}"><h3>{k}. {e(c['origen'])} <small>pág. {c['pag']} del PDF</small></h3>
<p class=t>{'…' if c['ini'] > 350 else ''}{e(t[max(0, c['ini'] - 350):c['ini']])}<mark>{e(c['fragmento'])}</mark>{e(t[c['fin']:c['fin'] + 250])}{'…' if len(t) > c['fin'] + 250 else ''}</p>
<p><b>{'Remite a 1 destino' if n == 1 else f'Remite a {n} destinos'}:</b></p>{''.join(map(destino, c['destinos']))}{lim}
<p class=b><button data-v=si>Correcta</button><button data-v=faltan>Faltan destinos</button><button data-v=no>Destino equivocado</button><button data-v=duda>Duda</button><input placeholder="Nota (opcional)" aria-label="Nota de {e(c['origen'])}"></p></article>""")
    B, tot = [], 0
    for k, i in enumerate(m20, 1):
        cuerpo, n = [], 0
        for p in parrafos(i):
            t, pos, out = p["texto"], 0, ""
            for c in sorted(por_origen[p["id"]], key=lambda c: c["ini"]):
                d = "; ".join(" o ".join(q["candidatos"]) or q["situacion"].replace("_", " ") for q in c["destinos"])
                out += e(t[pos:c["ini"]]) + f'<mark>{e(c["fragmento"])}</mark><sup>→ {e(d)}</sup>'
                pos, n = c["fin"], n + 1
            cuerpo.append(f"<p>{e(p.get('marcador', ''))}{out + e(t[pos:])}</p>")
        tot += n
        B.append(f"""<article data-art="{e(i)}" data-n="{n}"><h3>{k}. {e(i)} <small>pág. {N[i]['pag']} del PDF · {n} citas extraídas</small></h3><div class=t>{''.join(cuerpo)}</div>
<p class=b><label>Citas omitidas <input type=number min=0></label><input placeholder="¿Cuáles?" aria-label="Omitidas en {e(i)}"></p></article>""")

    pagina = """<!DOCTYPE html><html lang=es><meta charset=utf-8><meta name=viewport content="width=device-width"><title>Revisión manual de remisiones</title>
<style>body{font:17px/1.55 Georgia,serif;max-width:820px;margin:auto;padding:0 18px 80px;color:#1c2024;background:#fff}h1{font-size:26px;margin:24px 0 8px}h2{font-size:21px;margin-top:48px}
h3{font-size:17px;margin:0 0 6px}small,sup,button,input,label,#res,code{font-family:system-ui,sans-serif}small{color:#59636e;font-weight:400}sup{font-size:11px;color:#0b5cad;vertical-align:baseline}
code{font-size:14px}article{border-top:1px solid #cfd6dd;padding:18px 0}mark{background:#ffe08a}pre{white-space:pre-wrap;font:15px/1.5 Georgia,serif;background:#f4f6f8;padding:10px;margin:6px 0}
.av{color:#9a3d00}button{font-size:15px;padding:6px 12px;margin-right:6px;border:1px solid #8b96a1;background:#fff;color:#1c2024;border-radius:4px;cursor:pointer}
button[aria-pressed=true]{background:#0b5cad;color:#fff;border-color:#0b5cad}input{font-size:15px;padding:6px;border:1px solid #8b96a1;border-radius:4px;max-width:100%}input[type=number]{width:70px;margin-right:8px}
#res{position:sticky;top:0;background:#fff;border-bottom:2px solid #1c2024;padding:10px 0;font-size:15px;z-index:1}#res button{float:right}</style>
<h1>Revisión manual de remisiones</h1><div id=res><button id=guardar>Guardar respuestas</button><div id=c></div><div id=o></div></div>
<p>Cada tarjeta es una cita completa. Es correcta si están todos los destinos que dice el texto y ninguno de más. Que un destino ya no exista no la hace incorrecta: se revisa la lectura. Tus respuestas anteriores a citas de un solo destino ya están marcadas. Las respuestas quedan en este navegador; «Guardar respuestas» descarga un archivo con ellas.</p>
<h2>100 citas al azar</h2>%A%<h2>20 artículos completos</h2><p>Lo resaltado es lo que se extrajo. Anota cuántas citas faltan; escribe 0 si no falta ninguna.</p>%B%
<script>const K='map-revision-%K%',$=(s,r=document)=>[...r.querySelectorAll(s)];let d={};try{d=JSON.parse(localStorage[K]||'null')||%R%}catch{d=%R%}
function pinta(){let n={si:0,faltan:0,no:0,duda:0},om=0,ex=0,ar=0;$('article').forEach(a=>{const k=a.dataset.id||a.dataset.art,v=d[k]||{};
$('.b button',a).forEach(b=>b.setAttribute('aria-pressed',v.v===b.dataset.v));if(v.v)n[v.v]++;
if(a.dataset.art&&v.om!=null&&v.om!==''){ar++;om+=+v.om;ex+=+a.dataset.n}});const t=n.si+n.no+n.faltan+n.duda,p=(x,y)=>y?(100*x/y).toFixed(1)+' %':'—';
c.textContent=`Revisadas ${t} de 100 · correctas ${n.si} · con faltantes ${n.faltan} · equivocadas ${n.no} · dudas ${n.duda} · aciertos ${p(n.si,n.si+n.no+n.faltan)}`;
o.textContent=`Artículos revisados ${ar} de 20 · omitidas ${om} · extraídas ${ex} · omisión ${p(om,om+ex)}`}
function guarda(){try{localStorage[K]=JSON.stringify(d)}catch{}pinta()}
$('article').forEach(a=>{const k=a.dataset.id||a.dataset.art,v=d[k]||(d[k]={});$('.b button',a).forEach(b=>b.onclick=()=>{v.v=v.v===b.dataset.v?null:b.dataset.v;guarda()});
$('input',a).forEach(i=>{const f=i.type==='number'?'om':'nota';i.value=v[f]??'';i.oninput=()=>{v[f]=i.value;guarda()}})});
guardar.onclick=()=>{const l=document.createElement('a');l.href=URL.createObjectURL(new Blob([JSON.stringify(d,null,1)],{type:'application/json'}));l.download='respuestas.json';l.click()};pinta()</script></html>"""
    (RAIZ / "revision").mkdir(exist_ok=True)
    clave = str(sum(ord(x) * (k + 1) for k, x in enumerate(json.dumps([[c["origen"], c["ini"], c["destinos"]] for c in m100]) + "".join(m20))))
    datos = json.dumps(resp, ensure_ascii=False).replace("<", "\\u003c")
    (RAIZ / "revision/muestra.html").write_text(pagina.replace("%K%", clave).replace("%R%", datos).replace("%A%", "\n".join(A)).replace("%B%", "\n".join(B)), "utf-8")
    (RAIZ / "datos/muestras.json").write_text(json.dumps({"semilla": SEMILLA, "citas": [c["id"] for c in m100], "articulos": m20}, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"revision/muestra.html: 100 de {len(disp)} citas, {sum(len(c['destinos']) > 1 for c in m100)} con varios destinos; "
          f"{len(resp)} respuestas conservadas; 20 artículos con {tot} citas")


if __name__ == "__main__":
    main()
