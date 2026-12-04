#!/usr/bin/env python3
"""Mide los silencios de las grabaciones de Vimeo (solo números, sin contenido).

Lee analisis/lista.txt: una huella por línea (primeros 16 caracteres del
sha256 del id de Vimeo). Así el repositorio público no muestra qué vídeos son.
Recorre los vídeos de la cuenta, calcula la huella de cada id y analiza solo
los que están en la lista y en este trozo (PARTE de PARTES).

Para cada vídeo descarga la versión más ligera, extrae el audio y pasa
ffmpeg silencedetect. Guarda en salida/parte-N.json:
  {huella: {"duracion": s, "silencios": [[inicio, dur], ...]}}
"""
import hashlib
import json
import os
import re
import subprocess
import urllib.request

API = "https://api.vimeo.com"
ACCEPT = "application/vnd.vimeo.*+json;version=3.4"
RUIDO = os.environ.get("RUIDO", "-35dB")
MINIMO = os.environ.get("MINIMO", "0.8")


def get(url, token):
    req = urllib.request.Request(url, headers={"Authorization": f"bearer {token}", "Accept": ACCEPT})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read().decode())


def huella(vid):
    return hashlib.sha256(vid.encode()).hexdigest()[:16]


def main():
    token = os.environ["VIMEO_TOKEN"].strip()
    parte = int(os.environ.get("PARTE", "0"))
    partes = int(os.environ.get("PARTES", "1"))
    buscadas = [l.strip() for l in open("analisis/lista.txt") if l.strip()]
    mias = set(h for i, h in enumerate(sorted(buscadas)) if i % partes == parte)
    print(f"Parte {parte}/{partes}: {len(mias)} vídeos", flush=True)

    encontrados = {}
    url = f"{API}/me/videos?per_page=100&fields=uri,duration,download"
    while url and len(encontrados) < len(mias):
        pagina = get(url, token)
        for v in pagina.get("data", []):
            vid = v["uri"].split("/")[-1]
            h = huella(vid)
            if h in mias:
                encontrados[h] = v
        sig = (pagina.get("paging") or {}).get("next")
        url = API + sig if sig else None

    resultado = {}
    for n, (h, v) in enumerate(sorted(encontrados.items()), 1):
        opciones = [d for d in (v.get("download") or []) if d.get("link")]
        if not opciones:
            resultado[h] = {"error": "sin descarga"}
            continue
        d = min(opciones, key=lambda x: (x.get("width") or 99999, x.get("size") or 0))
        try:
            subprocess.run(["curl", "-sSfL", "--retry", "3", "-o", "v.mp4", d["link"]], check=True)
            p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", "v.mp4", "-vn",
                                "-af", f"silencedetect=noise={RUIDO}:d={MINIMO}", "-f", "null", "-"],
                               capture_output=True, text=True)
            ini = None
            sil = []
            for linea in p.stderr.splitlines():
                m = re.search(r"silence_start: ([\d.]+)", linea)
                if m:
                    ini = float(m.group(1))
                m = re.search(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", linea)
                if m and ini is not None:
                    sil.append([round(ini, 2), round(float(m.group(2)), 2)])
                    ini = None
            resultado[h] = {"duracion": v.get("duration"), "silencios": sil}
            total = sum(s[1] for s in sil)
            print(f"  {n}/{len(encontrados)} {h}: {len(sil)} silencios, {total/60:.1f} min", flush=True)
        except subprocess.CalledProcessError:
            resultado[h] = {"error": "fallo descarga"}
        finally:
            if os.path.exists("v.mp4"):
                os.remove("v.mp4")
    for h in mias - set(encontrados):
        resultado[h] = {"error": "no encontrado"}
    os.makedirs("salida", exist_ok=True)
    json.dump(resultado, open(f"salida/parte-{parte}.json", "w"))


if __name__ == "__main__":
    main()
