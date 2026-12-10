#!/usr/bin/env python3
"""Robot de reels de @networkexplicado.
Lee un guion (reels/<slug>.json), pone la voz con HeyGen (texto -> voz con tiempos de cada palabra),
dibuja el vídeo sincronizado (muñecos + texto palabra a palabra), mezcla voz + música + sonidos
y, si el guion dice "publicar": true, lo sube a Instagram como reel.
Secretos (GitHub Actions): HEYGEN_API_KEY, INSTAGRAM_TOKEN. Nunca se imprimen.
"""
import json, os, sys, math, subprocess, time, urllib.request, urllib.parse, wave
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import motor as M

W, H, FPS = M.W, M.H, M.FPS
SALIDA = 'reels/salida'
IG_USER = os.environ.get('IG_USER_ID', '17841434579287403')
GRAPH = 'https://graph.facebook.com/v23.0'

def log(*a): print(*a, flush=True)

def http(url, data=None, headers=None, method=None, timeout=120):
    h = dict(headers or {})
    body = None
    if data is not None:
        if isinstance(data, (bytes, bytearray)): body = data
        else: body = json.dumps(data).encode(); h.setdefault('Content-Type', 'application/json')
    req = urllib.request.Request(url, data=body, headers=h, method=method or ('POST' if body is not None else 'GET'))
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r: return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()

# ------------------------------------------------------------------ VOZ (HeyGen)
def elegir_voz(key):
    st, b = http('https://api.heygen.com/v3/models/audio/voices?type=public&limit=50&language=es&gender=male', headers={'X-Api-Key': key})
    data = json.loads(b or b'{}')
    lista = data.get('data') or data.get('voices') or []
    if isinstance(lista, dict): lista = lista.get('voices') or lista.get('items') or []
    os.makedirs(SALIDA, exist_ok=True)
    resumen = []
    for v in lista:
        txt = json.dumps(v, ensure_ascii=False).lower()
        resumen.append({k: v.get(k) for k in ('voice_id', 'name', 'language', 'gender', 'locale', 'tags', 'preview_audio_url', 'status') if k in v})
    json.dump({'status': st, 'error': (b[:300].decode('utf-8','ignore') if st != 200 else ''), 'total': len(lista), 'muestra': resumen[:400]}, open(f'{SALIDA}/voces.json', 'w'), ensure_ascii=False, indent=1)
    def score(v):
        t = json.dumps(v, ensure_ascii=False).lower(); s = 0
        if 'spanish' in t or '"es' in t or 'español' in t: s += 10
        if 'spain' in t or 'es-es' in t or 'castil' in t: s += 3
        if '"active"' in t: s += 1
        if '"male"' in t: s += 2
        return s
    lista = sorted(lista, key=score, reverse=True)
    if not lista or score(lista[0]) < 10: raise SystemExit('No encuentro una voz en español en HeyGen (mira reels/salida/voces.json)')
    v = lista[0]
    return v.get('voice_id') or v.get('id'), v.get('name')

def voz_heygen(texto, voice_id, key, wav_out):
    body = {'voice_id': voice_id, 'text': texto, 'language': 'es', 'speed': 1.05, 'with_timestamps': True,
            'output_format': {'encoding': 'mp3', 'sample_rate_hertz': 44100, 'bitrate_bps': 192000}}
    st, b = http('https://api.heygen.com/v3/models/audio/tts', body, {'X-Api-Key': key})
    if st != 200: raise SystemExit(f'HeyGen TTS error {st}: {b[:300]!r}')
    d = json.loads(b).get('data') or {}
    url = d.get('audio_url')
    st2, mp3 = http(url)
    open('voz.mp3', 'wb').write(mp3)
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'voz.mp3', '-ac', '1', '-ar', '44100', wav_out], check=True)
    chars = d.get('original_characters') or d.get('characters') or []
    palabras, cur, t0, t1 = [], '', None, None
    for c in chars:
        ch = c.get('text') or c.get('character') or ''
        if ch.strip() == '':
            if cur: palabras.append((cur, t0, t1)); cur = ''
            continue
        if not cur: t0 = float(c.get('start_time', 0))
        cur += ch; t1 = float(c.get('end_time', t0))
    if cur: palabras.append((cur, t0, t1))
    if not palabras:  # sin tiempos: reparto uniforme
        dur = float(d.get('duration') or 30); ws = texto.split()
        palabras = [(w, i * dur / len(ws), (i + 1) * dur / len(ws)) for i, w in enumerate(ws)]
    return palabras, float(d.get('duration') or palabras[-1][2])

# ------------------------------------------------------------------ DIBUJO
PERS = {'luis': M.LUIS, 'ana': M.ANA}
def personajes(im, lista, t):
    n = len(lista)
    xs = {1: [540], 2: [330, 750], 3: [220, 540, 860]}.get(n, [540])
    sc = {1: 1.05, 2: 0.95, 3: 0.8}.get(n, 1)
    for i, p in enumerate(lista):
        spr = M.sprite(PERS[p.get('quien', 'luis')], p.get('cara', 'smile'), phone=bool(p.get('movil')))
        M.put(im, spr, p.get('x', xs[i]), 1560 + M.bob(t + i * .5, 1.6 if p.get('anima', True) else 0.0, 5), p.get('escala', sc))

def texto_voz(im, palabras, t, destacar, y0=230):
    """Subtítulo palabra a palabra sincronizado con la voz (trozos de hasta 7 palabras)."""
    if not palabras: return
    trozos, cur = [], []
    for w in palabras:
        cur.append(w)
        if len(cur) >= 7 or w[0][-1:] in '.?!…': trozos.append(cur); cur = []
    if cur: trozos.append(cur)
    act = None
    for k, tr in enumerate(trozos):
        fin = trozos[k + 1][0][1] if k + 1 < len(trozos) else 1e9
        if tr[0][1] - 0.15 <= t < fin: act = tr
    if act is None: act = trozos[0] if t < trozos[0][0][1] else trozos[-1]
    d = ImageDraw.Draw(im); f = M.font(M.FF, 76)
    lines, ln = [], []
    for w in act:
        test = ' '.join(x[0] for x in ln + [w])
        if d.textlength(test, font=f) > W - 170 and ln: lines.append(ln); ln = [w]
        else: ln.append(w)
    lines.append(ln)
    y = y0
    layer = Image.new('RGBA', im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
    for ln in lines:
        ws = [ld.textlength(x[0] + ' ', font=f) for x in ln]
        x = (W - sum(ws) + ld.textlength(' ', font=f)) / 2
        for (w, a, b), ww in zip(ln, ws):
            p = (t - a + 0.05) / 0.15
            if p > 0:
                k = M.ease(p); clean = w.strip('.,…?¿¡!«»"').lower()
                col = (255, 196, 64) if clean in destacar else (255, 255, 255)
                al = int(255 * k)
                ld.text((x + 4, y + 6 + (1 - k) * 24), w, font=f, fill=(0, 0, 0, int(al * .45)))
                ld.text((x, y + (1 - k) * 24), w, font=f, fill=col + (al,))
            x += ww
        y += 96
    im.alpha_composite(layer)

def dibujar(esc, t, dur, palabras):
    tipo = esc.get('tipo', 'escena')
    im = M.bg(esc.get('fondo', 'stage')); d = ImageDraw.Draw(im)
    if tipo == 'portada':
        k = M.back(t / 0.35)
        lineas = esc.get('titulo', [])
        for i, txt in enumerate(lineas):
            ult = i == len(lineas) - 1
            f = M.font(M.FB, int((150 if ult else 118) * max(.05, min(1, k))))
            while d.textlength(txt, font=f) > W - 80 and f.size > 40: f = M.font(M.FB, f.size - 6)
            y = 230 + i * 150 + (30 if ult else 0)
            col = (240, 60, 70) if ult and len(lineas) > 1 else (255, 255, 255)
            d.text((540 - d.textlength(txt, font=f) / 2 + 5, y + 6), txt, font=f, fill=(0, 0, 0))
            d.text((540 - d.textlength(txt, font=f) / 2, y), txt, font=f, fill=col)
        if esc.get('etiqueta'):
            k2 = M.back((t - .5) / .4)
            if k2 > 0: M.pill(d, 540, 340 + len(lineas) * 150, esc['etiqueta'], (255, 196, 64), (30, 20, 50), int(58 * max(.05, k2)))
        personajes(im, esc.get('personajes', []), t)
        return im
    # escena normal y cta
    if esc.get('calendario'):
        c = esc['calendario']; seq = list(range(c.get('de', 1), c.get('a', 4) + 1)); per = max(.4, (dur - .5) / len(seq))
        n = seq[min(len(seq) - 1, int(t / per))]
        M.rr(d, [720, 640, 1000, 900], 22, (255, 255, 255)); M.rr(d, [720, 640, 1000, 720], 22, (220, 60, 60)); d.rectangle([720, 690, 1000, 720], fill=(220, 60, 60))
        f = M.font(M.FB, 52); d.text((860 - d.textlength(c.get('texto', 'MES'), font=f) / 2, 650), c.get('texto', 'MES'), font=f, fill=(255, 255, 255))
        fk = M.back((t % per) / .25); f2 = M.font(M.FB, int(150 * max(.3, min(1.15, fk))))
        d.text((860 - d.textlength(str(n), font=f2) / 2, 810 - f2.size * .55), str(n), font=f2, fill=(40, 40, 60))
    if esc.get('libros'):
        nb = min(12, int(t / .45) + 1); cols = [(240, 176, 60), (90, 180, 120), (230, 90, 90), (120, 160, 240), (200, 120, 220)]
        for i in range(nb): M.rr(d, [130 + (i % 2) * 12, 1400 - i * 38, 300 + (i % 2) * 12, 1434 - i * 38], 6, cols[i % 5])
    if esc.get('barras'):
        f = M.font(M.FB, 58); lab = esc['barras'].get('texto', 'HABILIDAD')
        d.text((540 - d.textlength(lab, font=f) / 2, 560), lab, font=f, fill=(255, 255, 255))
        for row, (quien, fin) in enumerate(esc['barras'].get('valores', [['ana', .92], ['luis', .06]])):
            y = 690 + row * 140; c = PERS[quien]; val = M.ease((t - .4) / max(1, dur - 1)) * fin if fin > .2 else fin
            d.text((120, y - 4), c['name'], font=M.font(M.FB, 50), fill=(255, 255, 255))
            M.rr(d, [260, y, 960, y + 56], 28, (255, 255, 255, 40)); M.rr(d, [260, y, 260 + max(56, int(700 * val)), y + 56], 28, c['shirt'])
    if esc.get('burbujas'):
        for i in range(16):
            t0 = .3 + i * .55; p = (t - t0) / 2.2
            if 0 < p < 1:
                x = 640 + math.sin(i * 2.3) * 230 + p * 40; y = 1060 - p * 380; ok = i % 4 == 3
                a = int(255 * (1 - M.ease((p - .7) / .3)))
                lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
                ld.rounded_rectangle([x - 60, y - 44, x + 60, y + 44], 30, fill=((60, 190, 110) if ok else (230, 80, 90)) + (a,))
                ff = M.font(M.FB, 64); s = 'SÍ' if ok else 'NO'
                ld.text((x - ld.textlength(s, font=ff) / 2, y - 40), s, font=ff, fill=(255, 255, 255, a)); im.alpha_composite(lay)
    personajes(im, esc.get('personajes', []), t)
    if esc.get('preguntas'):
        for i, x in enumerate((330, 750)):
            k = M.back((t - .5 - i * .25) / .4)
            if k > 0:
                f = M.font(M.FB, int(150 * k)); d.text((x - d.textlength('?', font=f) / 2, 700), '?', font=f, fill=(255, 196, 64))
    if esc.get('contador'):
        c = esc['contador']; de, a = c.get('de', 0), c.get('a', 0)
        n = int(de + (a - de) * M.ease((t - .3) / max(.5, dur - .8)))
        M.pill(d, 540, 560 if tipo != 'cta' else 640, f"{c.get('texto', '')}: {n}", (20, 20, 36), tuple(c.get('color', [255, 110, 110])), 60)
    if tipo == 'cta':
        k = M.back(t / .4)
        if esc.get('etiqueta'): M.pill(d, 540, 330, esc['etiqueta'], (255, 196, 64), (30, 20, 50), int(70 * max(.05, k)))
        k2 = M.ease((t - .7) / .4)
        if esc.get('sub') and k2 > 0:
            f = M.font(M.FF, 64); s = esc['sub']; d.text((540 - d.textlength(s, font=f) / 2, 470), s, font=f, fill=(255, 255, 255, int(255 * k2)))
        k3 = M.ease((t - 1.6) / .4)
        if esc.get('mini') and k3 > 0:
            f = M.font(M.FB2, 56); s = esc['mini']; d.text((540 - d.textlength(s, font=f) / 2, 580), s, font=f, fill=(255, 196, 64, int(255 * k3)))
    else:
        texto_voz(im, palabras, t, [x.lower() for x in esc.get('destacar', [])])
    return im

# ------------------------------------------------------------------ MÚSICA Y MEZCLA
def musica(dur, cortes, sr=44100):
    n = int(sr * dur); a = np.zeros(n); beat = .5
    for i in range(int(dur / beat) + 1):
        s0 = int(i * beat * sr); L = int(.25 * sr); tl = np.arange(L) / sr
        seg = np.sin(2 * np.pi * (55 + 90 * np.exp(-tl * 40)) * tl) * np.exp(-tl * 18) * .6
        a[s0:s0 + L] += seg[:max(0, min(L, n - s0))]
        if i % 2:
            L2 = int(.12 * sr); nz = np.random.randn(L2) * np.exp(-np.arange(L2) / sr * 35) * .12; a[s0:s0 + L2] += nz[:max(0, min(L2, n - s0))]
    ch = [[220, 277.2, 329.6], [196, 246.9, 293.7], [174.6, 220, 261.6], [196, 246.9, 293.7]]
    for j in range(int(dur / 2) + 1):
        s0 = int(j * 2 * sr); L = 2 * sr; tl = np.arange(L) / sr; env = np.minimum(1, tl * 8) * np.exp(-tl * .6)
        seg = sum(np.sin(2 * np.pi * f * tl) + .3 * np.sin(4 * np.pi * f * tl) for f in ch[j % 4]) * env * .07
        a[s0:s0 + L] += seg[:max(0, min(L, n - s0))]
    a = a / (np.max(np.abs(a)) + 1e-9) * .22
    for c in cortes:
        s0 = int(c * sr); L = int(.09 * sr); tl = np.arange(L) / sr
        seg = np.sin(2 * np.pi * (900 - 4000 * tl) * tl) * np.exp(-tl * 45) * .3; a[s0:s0 + L] += seg[:max(0, min(L, n - s0))]
    return a

def leer_wav(p):
    w = wave.open(p); x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float) / 32767; return x

def escribir_wav(p, x, sr=44100):
    x = np.clip(x, -1, 1); w = wave.open(p, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((x * 32767).astype(np.int16).tobytes()); w.close()

# ------------------------------------------------------------------ INSTAGRAM
def publicar(mp4, caption, token, prueba=False):
    q = lambda d: urllib.parse.urlencode(d).encode()
    params = {'media_type': 'REELS', 'upload_type': 'resumable', 'caption': caption,
              'share_to_feed': 'true', 'thumb_offset': '600', 'access_token': token}
    if prueba:  # reel de prueba: solo a no seguidores; pasa al perfil solo si funciona bien
        params['trial_params'] = json.dumps({'graduation_strategy': 'SS_PERFORMANCE'})
    st, b = http(f'{GRAPH}/{IG_USER}/media', q(params), {'Content-Type': 'application/x-www-form-urlencoded'})
    if st != 200 and prueba:
        log('Instagram no aceptó el reel de prueba, se publica normal:', b[:200])
        params.pop('trial_params'); prueba = False
        st, b = http(f'{GRAPH}/{IG_USER}/media', q(params), {'Content-Type': 'application/x-www-form-urlencoded'})
    if st != 200: raise SystemExit(f'Instagram (crear) {st}: {b[:300]!r}')
    # Instagram a veces falla al recibir o procesar el vídeo (ProcessingFailedError) aunque
    # el archivo esté bien: se reintenta con un contenedor nuevo hasta 3 veces.
    data = open(mp4, 'rb').read()
    for intento in range(1, 4):
        if intento > 1:
            log(f'Reintento {intento}/3 en 60 s con un contenedor nuevo')
            time.sleep(60)
            st, b = http(f'{GRAPH}/{IG_USER}/media', q(params), {'Content-Type': 'application/x-www-form-urlencoded'})
            if st != 200: raise SystemExit(f'Instagram (crear) {st}: {b[:300]!r}')
        cid = json.loads(b)['id']
        st, b = http(f'https://rupload.facebook.com/ig-api-upload/v23.0/{cid}', data,
                     {'Authorization': f'OAuth {token}', 'offset': '0', 'file_size': str(len(data))}, timeout=600)
        if st != 200:
            log(f'Instagram (subir) {st}: {b[:300]!r}')
            if intento == 3: raise SystemExit(f'Instagram (subir) {st} tras 3 intentos: {b[:300]!r}')
            continue
        sc = None
        for _ in range(60):
            time.sleep(10)
            st, b = http(f'{GRAPH}/{cid}?' + urllib.parse.urlencode({'fields': 'status_code,status', 'access_token': token}))
            sc = json.loads(b).get('status_code')
            log('estado contenedor:', sc)
            if sc in ('FINISHED', 'ERROR'): break
        if sc == 'FINISHED': break
        log(f'Instagram (procesar) {sc}: {b[:300]!r}')
        if intento == 3: raise SystemExit(f'Instagram (procesar) tras 3 intentos: {b[:300]!r}')
    st, b = http(f'{GRAPH}/{IG_USER}/media_publish', q({'creation_id': cid, 'access_token': token}),
                 {'Content-Type': 'application/x-www-form-urlencoded'})
    if st != 200: raise SystemExit(f'Instagram (publicar) {st}: {b[:300]!r}')
    mid = json.loads(b)['id']
    st, b = http(f'{GRAPH}/{mid}?' + urllib.parse.urlencode({'fields': 'permalink', 'access_token': token}))
    return mid, json.loads(b).get('permalink'), prueba

# ------------------------------------------------------------------ PRINCIPAL
def main(ruta):
    g = json.load(open(ruta)); slug = g['slug']; os.makedirs(SALIDA, exist_ok=True)
    estado_p = f'{SALIDA}/{slug}.json'
    estado = json.load(open(estado_p)) if os.path.exists(estado_p) else {}
    key = os.environ.get('HEYGEN_API_KEY', '')
    escenas = g['escenas']
    textos = [e.get('voz', '').strip() for e in escenas]
    completo = ' '.join(t for t in textos if t)
    if g.get('voz_id') or key:
        vid = g.get('voz_id') or estado.get('voz_id')
        nombre = estado.get('voz_nombre')
        if not vid: vid, nombre = elegir_voz(key)
        palabras, dur_voz = voz_heygen(completo, vid, key, 'voz.wav')
        estado.update({'voz_id': vid, 'voz_nombre': nombre})
    else:
        raise SystemExit('Falta HEYGEN_API_KEY')
    # reparto de palabras por escena
    cuenta = [len(t.split()) for t in textos]; idx = 0; tiempos = []
    for c in cuenta: tiempos.append(palabras[idx: idx + c]); idx += c
    inicios = []
    for i, tw in enumerate(tiempos):
        inicios.append(0.0 if i == 0 else (tw[0][1] - 0.12 if tw else inicios[-1] + 2))
    total = dur_voz + 1.2
    fines = inicios[1:] + [total]
    # vídeo por escenas
    lista = []
    for i, e in enumerate(escenas):
        dur = max(1.0, fines[i] - inicios[i]); off = inicios[i]
        pal = [(w, a - off, b - off) for (w, a, b) in tiempos[i]]
        out = f'esc{i}.mp4'; tmp = out + '.tmp.mp4'
        p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                              '-c:v', 'libx264', '-crf', '19', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
        N = int(round(dur * FPS))
        for f in range(N):
            t = f / FPS; im = dibujar(e, t, dur, pal).convert('RGB')
            fi = min(1, (t / .15) if i else 1, (dur - t) / .15)
            if fi < 1: im = Image.blend(Image.new('RGB', (W, H)), im, max(0, fi))
            p.stdin.write(im.tobytes())
        p.stdin.close(); assert p.wait() == 0; os.replace(tmp, out); lista.append(out); log('escena', i, round(dur, 2), 's')
        if i == 0: dibujar(e, min(1.0, dur - .1), dur, pal).convert('RGB').save(f'{SALIDA}/{slug}-portada.jpg', quality=90)
    open('lista.txt', 'w').write(''.join(f"file '{x}'\n" for x in lista))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', 'lista.txt', '-c', 'copy', 'mudo.mp4'], check=True)
    vdur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', 'mudo.mp4']))
    voz = leer_wav('voz.wav'); sr = 44100; n = int(vdur * sr)
    mezcla = musica(vdur, inicios)[:n]; mezcla = np.pad(mezcla, (0, max(0, n - len(mezcla))))
    v = np.zeros(n); v[:min(n, len(voz))] = voz[:n] * 1.0
    escribir_wav('mezcla.wav', mezcla + v)
    final = f'{SALIDA}/{slug}.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', 'mudo.mp4', '-i', 'mezcla.wav', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k',
                    '-shortest', '-movflags', '+faststart', final], check=True)
    estado.update({'slug': slug, 'duracion': round(vdur, 1), 'generado': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())})
    if g.get('publicar') and not estado.get('permalink'):
        tok = os.environ.get('INSTAGRAM_TOKEN', '')
        if not tok: raise SystemExit('Falta INSTAGRAM_TOKEN')
        mid, link, fue_prueba = publicar(final, g.get('caption', ''), tok, bool(g.get('prueba')))
        estado.update({'publicado': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'media_id': mid, 'permalink': link, 'reel_de_prueba': fue_prueba})
        log('PUBLICADO', link)
    json.dump(estado, open(estado_p, 'w'), ensure_ascii=False, indent=1)
    log('OK', final)

if __name__ == '__main__':
    for r in sys.argv[1:]: main(r)
