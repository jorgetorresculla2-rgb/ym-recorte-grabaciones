# Robot de comentarios de @networkexplicado.
# Si alguien comenta la palabra GUÍA en un reel: respuesta pública corta + un mensaje privado con la guía.
# El repositorio es público: aquí NO se guardan nombres, usuarios ni textos de nadie, solo huellas (hash) de los comentarios ya atendidos y conteos.
import os, json, re, hashlib, unicodedata, urllib.request, urllib.parse, datetime
T = os.environ['INSTAGRAM_TOKEN']; IG = '17841434579287403'; G = 'https://graph.facebook.com/v23.0'
PRUEBA = os.environ.get('MODO', 'real') != 'real'
ESTADO = 'reels/salida/comentarios-estado.json'
GUIA = 'https://jorgetorresculla2-rgb.github.io/ym-recorte-grabaciones/guia/'
RESPUESTA = '¡Hecho! Te la acabo de mandar por privado 📩'
PRIVADO = ('¡Hola! Aquí tienes la guía «Los 7 errores del networker nuevo» 👉 ' + GUIA + '\n\n'
           'Para ayudarte mejor, ¿me dices 3 cosas?\n'
           '1) ¿Ya estás en alguna empresa de network o empiezas de cero?\n'
           '2) ¿Cuánto tiempo a la semana podrías dedicarle?\n'
           '3) ¿Qué te interesa más: aprender a hacerlo bien o conocer una oportunidad concreta?')

def req(path, data=None, **p):
    p['access_token'] = T
    url = f'{G}/{path}?' + urllib.parse.urlencode(p)
    body = json.dumps(data).encode() if data is not None else None
    r = urllib.request.Request(url, data=body, method='POST' if body else 'GET', headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(r, timeout=30) as x: return json.loads(x.read())
    except urllib.error.HTTPError as e:
        try: return {'error': json.loads(e.read()).get('error', {})}
        except Exception: return {'error': {'message': str(e)}}

def norm(s):
    s = unicodedata.normalize('NFD', s or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9 ]', ' ', s)

def huella(cid): return hashlib.sha256(('ne:' + cid).encode()).hexdigest()[:20]

try: est = json.load(open(ESTADO))
except Exception: est = {'hechos': [], 'dias': {}}
hechos = set(est.get('hechos', []))
ahora = datetime.datetime.now(datetime.timezone.utc)
hoy = ahora.strftime('%Y-%m-%d')
media = req(f'{IG}/media', fields='id,comments_count,timestamp', limit=25)
nuevos = errores = 0
for m in media.get('data', []):
    if not m.get('comments_count'): continue
    cs = req(f"{m['id']}/comments", fields='id,text,timestamp,from', limit=50)
    for c in cs.get('data', []):
        cid = c['id']; h = huella(cid)
        if h in hechos: continue
        if (c.get('from') or {}).get('id') == IG: continue
        if not re.search(r'\bguia\b', norm(c.get('text'))): continue
        ts = datetime.datetime.strptime(c['timestamp'], '%Y-%m-%dT%H:%M:%S%z')
        if (ahora - ts).days >= 7:   # Instagram solo deja responder en privado durante 7 días
            hechos.add(h); continue
        if PRUEBA:
            print('PRUEBA: comentario con GUÍA encontrado (no se responde)'); nuevos += 1; continue
        r1 = req(f'{IG}/messages', data={'recipient': {'comment_id': cid}, 'message': {'text': PRIVADO}})
        if 'error' in r1:
            errores += 1; print('ERROR privado:', (r1['error'].get('message') or '')[:200]); continue
        r2 = req(f'{cid}/replies', data={'message': RESPUESTA})
        if 'error' in r2: print('AVISO respuesta pública:', (r2['error'].get('message') or '')[:200])
        hechos.add(h); nuevos += 1
        print('Guía enviada por privado a un comentario nuevo')
d = est.setdefault('dias', {}).setdefault(hoy, {'guias': 0, 'errores': 0})
if not PRUEBA:
    d['guias'] += nuevos; d['errores'] += errores
    est['hechos'] = sorted(hechos)[-5000:]
    est['dias'] = dict(sorted(est['dias'].items())[-90:])
    est['actualizado'] = ahora.strftime('%Y-%m-%d %H:%M UTC')
    json.dump(est, open(ESTADO, 'w'), indent=1)
print(json.dumps({'nuevos': nuevos, 'errores': errores, 'modo': 'prueba' if PRUEBA else 'real'}))
if 'error' in media: print('ERROR leyendo reels:', media['error'].get('message'))
