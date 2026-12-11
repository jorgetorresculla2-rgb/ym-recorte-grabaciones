# Robot de comentarios de @networkexplicado.
# Si alguien comenta la palabra GUÍA en un reel: respuesta pública corta + un mensaje privado con la guía.
# El repositorio es público: aquí NO se guardan nombres, usuarios ni textos de nadie, solo huellas (hash) de los comentarios ya atendidos y conteos.
import os, json, re, hashlib, unicodedata, urllib.request, urllib.parse, datetime
T = os.environ['INSTAGRAM_TOKEN']; IG = '17841434579287403'; G = 'https://graph.facebook.com/v23.0'
PRUEBA = os.environ.get('MODO', 'real') != 'real'  # 'prueba' o 'correo' no responden a nadie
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

# ---------- Interesados: quien contesta por privado después de recibir la guía ----------
# Se avisa a Jorge por correo (Gmail SMTP con contraseña de aplicación en el secreto GMAIL_APP_PASSWORD).
# Los datos de la persona solo van en el correo: nunca se imprimen en el registro ni se guardan en el repositorio.
import smtplib, ssl
from email.mime.text import MIMEText
from email.header import Header
REMITE = 'jorgetorresculla2@gmail.com'; DESTINO = 'jorgetorresculla@gmail.com'
PW = os.environ.get('GMAIL_APP_PASSWORD', '').replace(' ', '')

if os.environ.get('MODO') == 'correo':
    try:
        msg = MIMEText('Prueba del robot de @networkexplicado: si te llega este correo, los avisos de interesados funcionan. ✅', 'plain', 'utf-8')
        msg['Subject'] = Header('✅ Prueba: el robot de @networkexplicado ya puede avisarte', 'utf-8'); msg['From'] = REMITE; msg['To'] = DESTINO
        with smtplib.SMTP_SSL('smtp.gmail.com', 465, context=ssl.create_default_context(), timeout=30) as s:
            s.login(REMITE, PW); s.sendmail(REMITE, [DESTINO], msg.as_string())
        print('CORREO DE PRUEBA ENVIADO')
    except Exception as e:
        print('ERROR correo de prueba:', type(e).__name__, str(e)[:120])
    raise SystemExit(0)
avisados = set(est.get('leads', []))
conv = req(f'{IG}/conversations', platform='instagram', limit=25,
           fields='id,updated_time,messages.limit(15){id,message,created_time,from}')
leads_nuevos = 0; sin_email = 0
for cv in conv.get('data', []):
    msgs = sorted((cv.get('messages') or {}).get('data', []), key=lambda m: m['created_time'])
    i_guia = max((i for i, m in enumerate(msgs) if (m.get('from') or {}).get('id') == IG and 'ym-recorte-grabaciones/guia' in (m.get('message') or '')), default=None)
    if i_guia is None: continue
    suyos = [m for m in msgs[i_guia + 1:] if (m.get('from') or {}).get('id') != IG and (m.get('message') or '').strip()]
    if not suyos: continue
    clave = hashlib.sha256(('lead:' + cv['id'] + ':' + suyos[-1]['id']).encode()).hexdigest()[:20]
    if clave in avisados: continue
    quien = (suyos[-1].get('from') or {}).get('username') or 'usuario'
    texto = '\n'.join('· ' + m['message'].strip() for m in suyos)
    t = norm(texto)
    cero = re.search(r'\b(cero|empiezo|empezando|nunca|ninguna|no estoy)\b', t)
    oport = re.search(r'\b(oportunidad|conocer|negocio|trabajar|empezar)\b', t)
    otra = re.search(r'\b(ya estoy|estoy en|trabajo con|soy de)\b', t)
    if cero and oport and not otra: etiqueta = '🔥 Posible interesado cualificado'
    elif otra: etiqueta = 'Ya está en otra empresa'
    else: etiqueta = 'Ha contestado'
    cuerpo = (f'{etiqueta}\n\nUsuario: @{quien}\nPerfil: https://www.instagram.com/{quien}/\n'
              f'Escríbele desde la app de Instagram, en los mensajes de @networkexplicado.\n\n'
              f'Lo que ha contestado:\n{texto}\n\n'
              'Recuerda: tienes 24 h desde su último mensaje para contestar con normalidad (y hasta 7 días como persona).\n'
              'Nada de cifras de ingresos ni promesas; si hablas de la empresa, preséntate como Socio Independiente.\n\n— Robot de @networkexplicado')
    if PRUEBA:
        print('PRUEBA: respuesta nueva a la guía encontrada (no se avisa)'); leads_nuevos += 1; continue
    if not PW:
        sin_email += 1; continue
    try:
        msg = MIMEText(cuerpo, 'plain', 'utf-8')
        msg['Subject'] = Header(f'💬 @networkexplicado · {etiqueta} · @{quien}', 'utf-8')
        msg['From'] = REMITE; msg['To'] = DESTINO
        with smtplib.SMTP_SSL('smtp.gmail.com', 465, context=ssl.create_default_context(), timeout=30) as s:
            s.login(REMITE, PW); s.sendmail(REMITE, [DESTINO], msg.as_string())
        avisados.add(clave); leads_nuevos += 1
        print('Aviso de interesado enviado por correo')
    except Exception as e:
        print('ERROR enviando correo:', type(e).__name__)
if 'error' in conv: print('ERROR leyendo conversaciones:', (conv['error'].get('message') or '')[:200])
if not PRUEBA:
    est['leads'] = sorted(avisados)[-5000:]
    dd = est['dias'].setdefault(hoy, {'guias': 0, 'errores': 0}); dd['avisos'] = dd.get('avisos', 0) + leads_nuevos
    if sin_email: dd['sin_email'] = dd.get('sin_email', 0) + sin_email
    json.dump(est, open(ESTADO, 'w'), indent=1)
print(json.dumps({'avisos_interesados': leads_nuevos, 'pendientes_sin_email': sin_email}))
