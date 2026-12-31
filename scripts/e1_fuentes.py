"""Etapa 1: descarga las fuentes oficiales y registra su procedencia.

- Si el PDF no existe, lo descarga. Si ya existe, nunca lo sobrescribe:
  solo comprueba que su huella coincida con la del manifiesto.
- La fecha de última reforma se lee del propio PDF, no se escribe a mano.
"""
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ORIG = RAIZ / "fuentes" / "originales"
MANIFIESTO = RAIZ / "fuentes" / "manifiesto.json"
CORTE = "2026-12-23"
FUENTES = {
    "CPEUM": "https://www.diputados.gob.mx/LeyesBiblio/pdf/CPEUM.pdf",
    "LAmp": "https://www.diputados.gob.mx/LeyesBiblio/pdf/LAmp.pdf",
}


def sha256(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def pdftotext(p, *opciones):
    r = subprocess.run(["pdftotext", "-enc", "UTF-8", *opciones, str(p), "-"],
                       capture_output=True, check=True)
    return r.stdout.decode("utf-8")


def ultima_reforma(p):
    """Devuelve (fecha ISO, frase literal) según la carátula del PDF."""
    m = re.search(r"[ÚU]ltima\s+reforma\s+publicada\s+DOF\s+(\d{2})-(\d{2})-(\d{4})",
                  pdftotext(p, "-f", "1", "-l", "1"), re.I)
    if not m:
        sys.exit(f"{p.name}: no encuentro la fecha de última reforma en la carátula")
    d, mes, a = m.groups()
    return f"{a}-{mes}-{d}", " ".join(m.group(0).split())


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ORIG.mkdir(parents=True, exist_ok=True)
    datos = json.loads(MANIFIESTO.read_text("utf-8")) if MANIFIESTO.exists() else {}
    previas = datos.get("fuentes", {})
    salida = {}
    for ley, url in FUENTES.items():
        p = ORIG / f"{ley}.pdf"
        reg = previas.get(ley)
        if p.exists():
            if not reg:
                sys.exit(f"{p} existe pero no está en el manifiesto; no conozco su origen")
            if sha256(p) != reg["sha256"]:
                sys.exit(f"{p}: la huella NO coincide con el manifiesto")
            print(f"{ley}: ya descargado, huella correcta")
        else:
            with urllib.request.urlopen(url, timeout=120) as r:
                cuerpo, cab, final = r.read(), r.headers, r.geturl()
            if not cuerpo.startswith(b"%PDF"):
                sys.exit(f"{url}: la respuesta no es un PDF (¿bloqueo?)")
            huella = hashlib.sha256(cuerpo).hexdigest()
            if reg and huella != reg["sha256"]:
                sys.exit(f"{ley}: el sitio publica hoy otra versión ({huella}); "
                         f"esta auditoría está fijada a {reg['sha256']}")
            p.write_bytes(cuerpo)
            if not reg:
                fecha, frase = ultima_reforma(p)
                reg = {
                    "url": url, "url_final": final,
                    "descargado": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
                    "http_last_modified": cab.get("Last-Modified"),
                    "bytes": len(cuerpo), "sha256": huella,
                    "ultima_reforma": fecha, "ultima_reforma_literal": frase,
                }
            print(f"{ley}: descargado")
        if reg["ultima_reforma"] > CORTE:
            sys.exit(f"{ley}: la reforma {reg['ultima_reforma']} es posterior al corte {CORTE}")
        salida[ley] = reg
        print(f"   última reforma {reg['ultima_reforma']}  sha256 {reg['sha256']}")
    datos.update(corte=CORTE, fuentes=salida)
    MANIFIESTO.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", "utf-8")


if __name__ == "__main__":
    main()
