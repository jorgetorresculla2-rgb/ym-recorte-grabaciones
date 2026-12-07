#!/usr/bin/env python3
# Reel piloto · Network marketing genérico · "Luis y Ana" (sin cifras de ingresos)
import math, subprocess, os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fuentes')
FB = os.path.join(D, 'BarlowCondensed-ExtraBold.ttf')
FB2 = os.path.join(D, 'BarlowCondensed-Bold.ttf')
FF = os.path.join(D, 'Figtree-var.ttf')
_fc = {}
def font(p, s):
    k = (p, s)
    if k not in _fc:
        f = ImageFont.truetype(p, s)
        if p == FF:
            try: f.set_variation_by_axes([800])
            except Exception: pass
        _fc[k] = f
    return _fc[k]

def ease(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
def back(x):
    x = max(0, min(1, x)); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

SKIN = (247, 205, 168); NAVY = (38, 46, 84); SHOE = (30, 30, 40)
LUIS = dict(name='LUIS', shirt=(52, 120, 230), dark=(36, 88, 180), hair=(58, 38, 28), long=False)
ANA = dict(name='ANA', shirt=(232, 60, 132), dark=(180, 38, 98), hair=(92, 52, 36), long=True)

def rr(d, box, r, fill): d.rounded_rectangle(box, r, fill=fill)

_sp = {}
def sprite(c, mood='smile', phone=False, sit=False):
    """Personaje dibujado a 3x y reducido (bordes suaves). 360x700 a 1x."""
    k = (c['name'], mood, phone, sit)
    if k in _sp: return _sp[k]
    S = 3; w, h = 360 * S, 700 * S
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    s = lambda v: int(v * S)
    cx = 180
    # sombra
    d.ellipse([s(70), s(672), s(290), s(698)], fill=(0, 0, 0, 70))
    # piernas
    if sit:
        rr(d, [s(110), s(470), s(250), s(540)], s(30), NAVY)
        rr(d, [s(110), s(500), s(160), s(660)], s(24), NAVY); rr(d, [s(200), s(500), s(250), s(660)], s(24), NAVY)
    else:
        rr(d, [s(118), s(470), s(168), s(668)], s(24), NAVY); rr(d, [s(192), s(470), s(242), s(668)], s(24), NAVY)
    rr(d, [s(100), s(648), s(172), s(680)], s(16), SHOE); rr(d, [s(188), s(648), s(260), s(680)], s(16), SHOE)
    # pelo largo detrás
    if c['long']:
        rr(d, [s(78), s(70), s(282), s(330)], s(80), c['hair'])
    # brazos
    rr(d, [s(52), s(250), s(102), s(470)], s(25), c['dark'])
    if phone:
        rr(d, [s(258), s(150), s(308), s(330)], s(25), c['dark'])
        d.ellipse([s(258), s(128), s(310), s(178)], fill=SKIN)
        rr(d, [s(262), s(40), s(330), s(150)], s(12), (30, 30, 46))
        rr(d, [s(268), s(48), s(324), s(142)], s(8), (120, 200, 255))
    else:
        rr(d, [s(258), s(250), s(308), s(470)], s(25), c['dark'])
        d.ellipse([s(256), s(452), s(310), s(506)], fill=SKIN)
    d.ellipse([s(50), s(452), s(104), s(506)], fill=SKIN)
    # cuerpo
    rr(d, [s(92), s(230), s(268), s(500)], s(46), c['shirt'])
    rr(d, [s(92), s(400), s(268), s(500)], s(46), c['dark'])
    rr(d, [s(92), s(230), s(268), s(440)], s(46), c['shirt'])
    # etiqueta de nombre
    rr(d, [s(118), s(320), s(242), s(372)], s(14), (255, 255, 255))
    f = font(FB, s(40)); tw = d.textlength(c['name'], font=f)
    d.text((s(cx) - tw / 2, s(322)), c['name'], font=f, fill=c['dark'])
    # cuello y cabeza
    rr(d, [s(160), s(200), s(200), s(245)], s(12), (230, 185, 150))
    d.ellipse([s(100), s(60), s(260), s(230)], fill=SKIN)
    d.ellipse([s(90), s(130), s(118), s(170)], fill=SKIN); d.ellipse([s(242), s(130), s(270), s(170)], fill=SKIN)
    # pelo
    if c['long']:
        d.pieslice([s(96), s(48), s(264), s(200)], 180, 360, fill=c['hair'])
        d.polygon([(s(110), s(120)), (s(180), s(80)), (s(150), s(130))], fill=c['hair'])
    else:
        d.pieslice([s(98), s(52), s(262), s(190)], 185, 355, fill=c['hair'])
        rr(d, [s(104), s(82), s(256), s(112)], s(14), c['hair'])
    # cara
    for ex in (152, 208):
        d.ellipse([s(ex - 9), s(140), s(ex + 9), s(160)], fill=(40, 30, 30))
        d.ellipse([s(ex - 3), s(143), s(ex + 2), s(148)], fill=(255, 255, 255))
    d.ellipse([s(128), s(166), s(150), s(180)], fill=(245, 160, 150)); d.ellipse([s(210), s(166), s(232), s(180)], fill=(245, 160, 150))
    if mood == 'smile':
        d.arc([s(150), s(160), s(210), s(200)], 20, 160, fill=(120, 40, 40), width=s(6))
    elif mood == 'worried':
        d.arc([s(156), s(186), s(204), s(214)], 200, 340, fill=(120, 40, 40), width=s(6))
        d.line([s(138), s(128), s(162), s(134)], fill=(60, 40, 30), width=s(5)); d.line([s(198), s(134), s(222), s(128)], fill=(60, 40, 30), width=s(5))
    else:
        d.line([s(160), s(192), s(200), s(192)], fill=(120, 40, 40), width=s(6))
    im = im.resize((360, 700), Image.LANCZOS)
    _sp[k] = im
    return im

def put(base, spr, cx, by, sc=1.0, alpha=1.0):
    if sc != 1.0:
        spr = spr.resize((max(1, int(spr.width * sc)), max(1, int(spr.height * sc))), Image.BILINEAR)
    if alpha < 1:
        a = spr.getchannel('A').point(lambda v: int(v * alpha)); spr = spr.copy(); spr.putalpha(a)
    base.alpha_composite(spr, (int(cx - spr.width / 2), int(by - spr.height)))

_bg = {}
def bg(kind):
    if kind in _bg: return _bg[kind].copy()
    top, bot = {'stage': ((40, 26, 84), (18, 14, 40)), 'home': ((92, 60, 50), (44, 28, 26)),
                'night': ((26, 34, 74), (10, 12, 30))}[kind]
    im = Image.new('RGB', (W, H)); d = ImageDraw.Draw(im)
    for y in range(H):
        t = y / H; d.line([(0, y), (W, y)], fill=tuple(int(top[i] * (1 - t) + bot[i] * t) for i in range(3)))
    glow = Image.new('L', (W, H), 0); gd = ImageDraw.Draw(glow)
    gd.ellipse([140, 700, 940, 1500], fill=70); glow = glow.filter(ImageFilter.GaussianBlur(160))
    im = Image.composite(Image.new('RGB', (W, H), (255, 220, 170)), im, glow)
    d = ImageDraw.Draw(im)
    if kind == 'home':
        d.rectangle([0, 1380, W, H], fill=(120, 78, 52))
        for x in range(0, W, 180): d.line([(x, 1380), (x - 120, H)], fill=(104, 66, 44), width=4)
    else:
        d.rectangle([0, 1380, W, H], fill=(30, 22, 58) if kind == 'stage' else (16, 18, 40))
    im = im.convert('RGBA'); _bg[kind] = im
    return im.copy()

def pill(d, cx, cy, text, fill, fg=(255, 255, 255), size=54, pad=34):
    f = font(FB, size); tw = d.textlength(text, font=f)
    rr(d, [cx - tw / 2 - pad, cy - size * 0.72, cx + tw / 2 + pad, cy + size * 0.72], int(size * 0.5), fill)
    d.text((cx - tw / 2, cy - size * 0.62), text, font=f, fill=fg)

def kinetic(im, phrases, t, y0=250):
    """Texto palabra a palabra arriba. phrases = [(ini, fin, 'texto', [palabras destacadas])]"""
    d = ImageDraw.Draw(im)
    for (a, b, txt, hi) in phrases:
        if not (a <= t < b): continue
        words = txt.split(); n = len(words)
        span = max(0.6, (b - a) * 0.62); step = span / n
        f = font(FF, 76); lines, cur = [], []
        for w_ in words:
            test = ' '.join(cur + [w_])
            if d.textlength(test, font=f) > W - 170 and cur: lines.append(cur); cur = [w_]
            else: cur.append(w_)
        lines.append(cur)
        fade_out = 1 - ease((t - (b - 0.25)) / 0.25)
        idx = 0; y = y0
        for ln in lines:
            widths = [d.textlength(w_ + ' ', font=f) for w_ in ln]
            x = (W - sum(widths) + d.textlength(' ', font=f)) / 2
            for w_, ww in zip(ln, widths):
                ta = a + idx * step; p = (t - ta) / 0.18
                if p > 0:
                    k = ease(p); clean = w_.strip('.,…?¿¡!').lower()
                    col = (255, 196, 64) if clean in hi else (255, 255, 255)
                    al = int(255 * k * fade_out)
                    layer = Image.new('RGBA', im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
                    ld.text((x + 4, y + 6 + (1 - k) * 30), w_, font=f, fill=(0, 0, 0, int(al * 0.45)))
                    ld.text((x, y + (1 - k) * 30), w_, font=f, fill=col + (al,))
                    im.alpha_composite(layer)
                x += ww; idx += 1
            y += 96

def bob(t, sp=2.2, amp=6): return math.sin(t * sp * math.pi) * amp

# ------------------------------------------------------------ ESCENAS
def s1(t):  # 0-5 s · Día 1
    im = bg('stage'); d = ImageDraw.Draw(im)
    # pista
    d.polygon([(380, 1380), (700, 1380), (1000, H), (80, H)], fill=(196, 88, 60))
    for x in (540,): d.line([(x, 1380), (x, H)], fill=(255, 255, 255), width=6)
    d.line([(330, 1440), (750, 1440)], fill=(255, 255, 255), width=10)
    k = back(t / 0.5); pill(d, 540, 640, 'DÍA 1', (20, 20, 36), (120, 200, 255), int(110 * max(0.01, k)), 46)
    put(im, sprite(LUIS), 380, 1470 + bob(t), 0.95)
    put(im, sprite(ANA), 700, 1470 + bob(t + .5), 0.95)
    kinetic(im, [(0.2, 5, 'Luis y Ana empezaron el mismo día.', ['luis', 'ana'])], t)
    return im

def s2(t):  # 5-9.5 s · mismas herramientas
    im = bg('stage'); d = ImageDraw.Draw(im)
    labels = [('MISMO SISTEMA', (90, 180, 120)), ('MISMAS HERRAMIENTAS', (240, 176, 60)), ('DISTINTO HÁBITO', (232, 60, 132))]
    for i, (lb, c) in enumerate(labels):
        k = back((t - 0.35 - i * 0.85) / 0.45)
        if k > 0: pill(d, 540, 610 + i * 150, lb, c, size=int(60 * max(0.05, k)))
    put(im, sprite(LUIS, 'neutral'), 330, 1560 + bob(t), 0.9)
    put(im, sprite(ANA), 750, 1560 + bob(t + .5), 0.9)
    kinetic(im, [(0.1, 4.5, 'Mismo sistema. Mismas herramientas.', ['sistema', 'herramientas'])], t)
    return im

def s3(t):  # 9.5-20 s · Luis espera
    im = bg('home'); d = ImageDraw.Draw(im)
    # ventana + calendario
    rr(d, [80, 640, 360, 900], 18, (36, 50, 96)); d.line([(220, 640), (220, 900)], fill=(92, 60, 50), width=12); d.line([(80, 770), (360, 770)], fill=(92, 60, 50), width=12)
    wk = min(4, 1 + int(max(0, t - 1.2) / 1.9))
    rr(d, [720, 640, 1000, 900], 22, (255, 255, 255)); rr(d, [720, 640, 1000, 720], 22, (220, 60, 60)); d.rectangle([720, 690, 1000, 720], fill=(220, 60, 60))
    f = font(FB, 52); txt = 'SEMANA'; d.text((860 - d.textlength(txt, font=f) / 2, 650), txt, font=f, fill=(255, 255, 255))
    fk = back(((t - 1.2) % 1.9) / 0.35) if t > 1.2 else 1
    f2 = font(FB, int(150 * max(0.2, min(1.15, fk)))); n = str(wk)
    d.text((860 - d.textlength(n, font=f2) / 2, 810 - f2.size * 0.55), n, font=f2, fill=(40, 40, 60))
    # sofá
    rr(d, [170, 1180, 910, 1420], 60, (60, 90, 190)); rr(d, [130, 1130, 260, 1420], 50, (48, 74, 160)); rr(d, [820, 1130, 950, 1420], 50, (48, 74, 160))
    put(im, sprite(LUIS, 'neutral' if t < 6 else 'worried'), 540, 1540 + bob(t, 0.8, 3), 0.95)
    # pila de libros creciendo
    nb = min(7, int(t / 1.3) + 1)
    cols = [(240, 176, 60), (90, 180, 120), (230, 90, 90), (120, 160, 240), (200, 120, 220), (240, 176, 60), (90, 180, 120)]
    for i in range(nb):
        rr(d, [740 + (i % 2) * 10, 1360 - i * 40, 900 + (i % 2) * 10, 1396 - i * 40], 6, cols[i])
    pill(d, 540, 560, 'INVITACIONES: 0', (20, 20, 36), (255, 110, 110), 56)
    kinetic(im, [(0.1, 4.8, 'Luis quería estar preparado antes de invitar.', ['preparado']),
                 (4.8, 10.5, 'Leía, veía vídeos… y esperaba.', ['esperaba'])], t)
    return im

def s4(t):  # 20-32 s · Ana invita
    im = bg('night'); d = ImageDraw.Draw(im)
    n = min(40, int(max(0, t - 0.8) * 4))
    pill(d, 540, 560, f'CONVERSACIONES: {n}', (20, 20, 36), (120, 230, 150), 56)
    put(im, sprite(ANA, 'smile', phone=True), 470, 1620 + bob(t, 1.6, 4), 1.0)
    # burbujas que salen del móvil
    for i in range(14):
        t0 = 0.8 + i * 0.75; p = (t - t0) / 2.4
        if 0 < p < 1:
            x = 640 + math.sin(i * 2.3) * 230 + p * 40; y = 1060 - p * 380
            ok = i % 4 == 3
            a = int(255 * (1 - ease((p - 0.7) / 0.3)))
            layer = Image.new('RGBA', im.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
            ld.rounded_rectangle([x - 60, y - 44, x + 60, y + 44], 30, fill=((60, 190, 110) if ok else (230, 80, 90)) + (a,))
            f = font(FB, 64); s_ = 'SÍ' if ok else 'NO'
            ld.text((x - ld.textlength(s_, font=f) / 2, y - 40), s_, font=f, fill=(255, 255, 255, a))
            im.alpha_composite(layer)
    kinetic(im, [(0.1, 5.2, 'Ana no se sentía preparada… e invitó igual.', ['igual']),
                 (5.2, 12, 'Muchos le dijeron que no. Siguió cada día.', ['no', 'cada', 'día'])], t)
    return im

def s5(t):  # 32-42 s · habilidad
    im = bg('stage'); d = ImageDraw.Draw(im)
    f = font(FB, 58)
    d.text((540 - d.textlength('HABILIDAD', font=f) / 2, 560), 'HABILIDAD', font=f, fill=(255, 255, 255, 200))
    for row, (c, val) in enumerate([(ANA, ease((t - 0.6) / 5.5) * 0.92), (LUIS, 0.06)]):
        y = 700 + row * 150
        f2 = font(FB, 50); d.text((120, y - 4), c['name'], font=f2, fill=(255, 255, 255))
        rr(d, [260, y, 960, y + 56], 28, (255, 255, 255, 40))
        rr(d, [260, y, 260 + max(56, int(700 * val)), y + 56], 28, c['shirt'])
    put(im, sprite(ANA, 'smile'), 720, 1560 + bob(t), 0.95 + 0.06 * ease((t - 0.6) / 5))
    put(im, sprite(LUIS, 'worried'), 340, 1560, 0.9)
    kinetic(im, [(0.1, 5.2, 'Cada conversación la hacía un poco mejor.', ['mejor']),
                 (5.2, 10, 'La seguridad llega haciendo, no esperando.', ['haciendo'])], t, y0=250)
    return im

def s6(t):  # 42-50 s · pregunta + CTA
    im = bg('stage'); d = ImageDraw.Draw(im)
    put(im, sprite(LUIS, 'neutral'), 330, 1540 + bob(t), 0.95)
    put(im, sprite(ANA), 750, 1540 + bob(t + .5), 0.95)
    for i, x in enumerate((330, 750)):
        k = back((t - 0.4 - i * 0.3) / 0.4)
        if k > 0:
            f = font(FB, int(140 * k)); d.text((x - d.textlength('?', font=f) / 2, 780 - f.size * 0.6 + bob(t + i, 1.4, 10)), '?', font=f, fill=(255, 196, 64))
    k = back((t - 4.3) / 0.45)
    if k > 0: pill(d, 540, 560, 'COMENTA: LUIS O ANA', (255, 196, 64), (30, 20, 50), int(58 * max(0.05, k)))
    k2 = ease((t - 5.4) / 0.4)
    if k2 > 0:
        f = font(FB2, 52); s_ = 'PARTE 2 MAÑANA'
        d.text((540 - d.textlength(s_, font=f) / 2, 630), s_, font=f, fill=(255, 255, 255, int(255 * k2)))
    kinetic(im, [(0.1, 4.2, '¿Tú eres Luis o eres Ana?', ['luis', 'ana']),
                 (4.2, 8, 'Escríbelo en comentarios.', ['comentarios'])], t)
    return im

def s0(t):  # portada / gancho 1,6 s
    im = bg('stage'); d = ImageDraw.Draw(im)
    put(im, sprite(LUIS, 'worried'), 330, 1560 + bob(t), 0.95)
    put(im, sprite(ANA, 'smile', phone=True), 750, 1560 + bob(t + .5), 0.95)
    k = back(t / 0.35)
    for i, (txt, col, sz) in enumerate([('EL QUE ESPERA', (255, 255, 255), 118), ('A ESTAR PREPARADO', (255, 255, 255), 118), ('NUNCA EMPIEZA', (240, 60, 70), 150)]):
        f = font(FB, int(sz * max(0.05, min(1, k)))); y = 260 + i * 150 + (40 if i == 2 else 0)
        d.text((540 - d.textlength(txt, font=f) / 2 + 5, y + 6), txt, font=f, fill=(0, 0, 0))
        d.text((540 - d.textlength(txt, font=f) / 2, y), txt, font=f, fill=col)
    pill(d, 540, 870, 'PARTE 1', (255, 196, 64), (30, 20, 50), 56)
    return im

SCENES = [('s0', s0, 1.6), ('s1', s1, 5.0), ('s2', s2, 4.5), ('s3', s3, 10.5), ('s4', s4, 12.0), ('s5', s5, 10.0), ('s6', s6, 8.0)]

def render(name, fn, dur, out):
    tmp = out + '.tmp.mp4'
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-crf', '18', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    N = int(round(dur * FPS))
    for i in range(N):
        t = i / FPS
        im = fn(t).convert('RGB')
        fi = min(1, (t / 0.2) if name != 's0' else 1, (dur - t) / 0.2)  # fundido corto a negro entre escenas
        if fi < 1: im = Image.blend(Image.new('RGB', (W, H)), im, max(0, fi))
        p.stdin.write(im.tobytes())
    p.stdin.close(); assert p.wait() == 0; os.replace(tmp, out)

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if mode == 'cover':
        s0(1.0).convert('RGB').save('portada-luis-ana.jpg', quality=92); sys.exit()
    if mode == 'frames':
        for name, fn, at in [('s1', s1, 3), ('s3', s3, 8), ('s4', s4, 7), ('s5', s5, 7), ('s6', s6, 6.5)]:
            fn(at).convert('RGB').save(f'f_{name}.jpg', quality=90)
    else:
        for name, fn, dur in SCENES:
            render(name, fn, dur, f'{name}.mp4'); print('ok', name, flush=True)
        with open('list.txt', 'w') as f:
            for name, _, _ in SCENES: f.write(f"file '{name}.mp4'\n")
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', 'list.txt', '-c', 'copy', 'reel-luis-ana.mp4'], check=True)
        print('done')
