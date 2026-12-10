#!/usr/bin/env python3
"""Recorta una grabación del Sistema YessMovement alojada en Vimeo.

Pasos:
  1. Descarga el vídeo original de Vimeo (calidad más alta disponible).
  2. Lo recorta con ffmpeg entre INICIO y FIN (corte exacto al fotograma).
  3. Según el MODO:
     - "prueba":   lo sube como vídeo NUEVO, sin listar y sin descargas, para
                   comparar antes de tocar nada. El original no se toca.
     - "aplicar":  lo sube como NUEVA VERSIÓN del mismo vídeo de Vimeo
                   (mismo enlace; la versión anterior queda en el historial).
     - "renombrar": no recorta nada; solo cambia el título (TITULO) del vídeo.
  Si llega TITULO y el modo es "aplicar" o "renombrar", también se cambia el
  nombre del vídeo en Vimeo.

Variables de entorno:
  VIMEO_TOKEN  (secreto del repositorio, nunca se imprime)
  VIMEO_ID     id del vídeo en Vimeo
  INICIO       segundo de inicio  (ej. 754, 12:34 o 1:02:03)
  FIN          segundo final (opcional; vacío = hasta el final)
  MODO         "prueba" (por defecto), "aplicar" o "renombrar"
  TITULO       nuevo título del vídeo en Vimeo (opcional)
"""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

API = "https://api.vimeo.com"
ACCEPT = "application/vnd.vimeo.*+json;version=3.4"
TROZO = 64 * 1024 * 1024  # 64 MB por PATCH de tus


def aviso(msg):
    print(msg, flush=True)


def a_segundos(texto):
    texto = (texto or "").strip()
    if not texto:
        return None
    partes = [float(p) for p in texto.split(":")]
    seg = 0.0
    for p in partes:
        seg = seg * 60 + p
    return seg


def peticion(metodo, url, token, datos=None, cabeceras=None, cuerpo=None):
    h = {"Authorization": f"bearer {token}", "Accept": ACCEPT}
    if datos is not None:
        cuerpo = json.dumps(datos).encode()
        h["Content-Type"] = "application/json"
    if cabeceras:
        h.update(cabeceras)
    req = urllib.request.Request(url, data=cuerpo, method=metodo, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            texto = r.read().decode() or "{}"
            return r.status, dict(r.headers), (json.loads(texto) if texto.strip().startswith("{") else {})
    except urllib.error.HTTPError as e:
        detalle = e.read().decode(errors="replace")[:500]
        raise SystemExit(f"Vimeo respondió {e.code} en {metodo} {url.split('?')[0]}: {detalle}")


def elegir_descarga(video):
    opciones = [d for d in (video.get("download") or []) if d.get("link")]
    if not opciones:
        raise SystemExit("Vimeo no da enlace de descarga. Revisa que la llave tenga el permiso 'video_files'.")
    fuente = [d for d in opciones if d.get("quality") == "source"]
    if fuente:
        return fuente[0]
    return max(opciones, key=lambda d: (d.get("width") or 0, d.get("size") or 0))


def subir_tus(upload_link, ruta, token):
    total = os.path.getsize(ruta)
    base = {"Tus-Resumable": "1.0.0"}
    with open(ruta, "rb") as f:
        offset = 0
        while offset < total:
            # Leer el offset real antes de cada trozo (por si un PATCH se cortó)
            _, hd, _ = peticion("HEAD", upload_link, token, cabeceras=base)
            offset = int({k.lower(): v for k, v in hd.items()}.get("upload-offset", offset))
            if offset >= total:
                break
            f.seek(offset)
            trozo = f.read(TROZO)
            cab = dict(base)
            cab.update({"Upload-Offset": str(offset), "Content-Type": "application/offset+octet-stream"})
            peticion("PATCH", upload_link, token, cabeceras=cab, cuerpo=trozo)
            offset += len(trozo)
            aviso(f"  subido {offset * 100 // total}%")


def renombrar(vid, titulo, token, obligatorio=False):
    titulo = (titulo or "").strip()
    if not titulo:
        return
    try:
        peticion("PATCH", f"{API}/videos/{vid}", token, datos={"name": titulo[:128]})
        aviso(f"TITULO CAMBIADO: el vídeo {vid} se llama ya «{titulo[:128]}».")
    except SystemExit as e:
        if obligatorio:
            raise
        aviso(f"AVISO TITULO: no se pudo cambiar el título ({e}). El recorte sí está hecho.")


def main():
    token = os.environ.get("VIMEO_TOKEN", "").strip()
    vid = os.environ.get("VIMEO_ID", "").strip()
    modo = (os.environ.get("MODO") or "prueba").strip().lower()
    titulo = os.environ.get("TITULO", "")
    ini = a_segundos(os.environ.get("INICIO"))
    fin = a_segundos(os.environ.get("FIN"))
    if not token:
        raise SystemExit("Falta el secreto VIMEO_TOKEN en el repositorio.")
    if not vid.isdigit():
        raise SystemExit("VIMEO_ID tiene que ser solo números.")
    if modo not in ("prueba", "aplicar", "renombrar"):
        raise SystemExit("MODO tiene que ser 'prueba', 'aplicar' o 'renombrar'.")
    if modo == "renombrar":
        if not titulo.strip():
            raise SystemExit("Para renombrar hace falta TITULO.")
        renombrar(vid, titulo, token, obligatorio=True)
        return
    if ini is None:
        raise SystemExit("Falta INICIO.")

    _, _, video = peticion("GET", f"{API}/videos/{vid}?fields=name,duration,download", token)
    nombre = video.get("name") or f"video-{vid}"
    duracion = float(video.get("duration") or 0)
    if fin is None or (duracion and fin > duracion):
        fin = duracion or None
    if fin is not None and fin <= ini:
        raise SystemExit("FIN tiene que ser mayor que INICIO.")
    aviso(f"Vídeo {vid}: «{nombre}», dura {duracion:.0f} s. Se queda de {ini:.1f} s a {fin if fin else 'final'} s.")

    d = elegir_descarga(video)
    aviso(f"Descargando calidad {d.get('quality')} ({d.get('width')}px)…")
    subprocess.run(["curl", "-sSfL", "--retry", "3", "-o", "original.mp4", d["link"]], check=True)

    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{ini:.3f}", "-i", "original.mp4"]
    if fin:
        cmd += ["-t", f"{fin - ini:.3f}"]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "recortado.mp4"]
    aviso("Recortando con ffmpeg (corte exacto)…")
    subprocess.run(cmd, check=True)
    os.remove("original.mp4")
    nueva = float(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", "recortado.mp4"],
        capture_output=True, text=True, check=True).stdout.strip())
    size = os.path.getsize("recortado.mp4")
    aviso(f"Recortado: {nueva:.0f} s ({size // (1024 * 1024)} MB).")

    if modo == "prueba":
        datos = {"name": f"[PRUEBA RECORTE] {nombre}",
                 "privacy": {"view": "unlisted", "download": False, "embed": "public"},
                 "upload": {"approach": "tus", "size": size}}
        _, _, nuevo = peticion("POST", f"{API}/me/videos", token, datos=datos)
        subir_tus(nuevo["upload"]["upload_link"], "recortado.mp4", token)
        aviso(f"PRUEBA lista: vídeo nuevo {nuevo['uri'].split('/')[-1]} (sin listar). El original {vid} no se ha tocado.")
    else:
        datos = {"file_name": f"{vid}-recortado.mp4",
                 "upload": {"status": "in_progress", "size": size, "approach": "tus"}}
        _, _, ver = peticion("POST", f"{API}/videos/{vid}/versions", token, datos=datos)
        subir_tus(ver["upload"]["upload_link"], "recortado.mp4", token)
        aviso(f"APLICADO: el vídeo {vid} tiene ya la versión recortada (mismo enlace). La anterior queda en el historial de Vimeo.")
        renombrar(vid, titulo, token)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        sys.exit(f"Falló un paso: {e.cmd[0]}")
