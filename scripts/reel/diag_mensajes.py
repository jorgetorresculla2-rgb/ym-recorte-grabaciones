# Diagnóstico SOLO LECTURA: qué permite el token para comentarios y mensajes.
# No imprime nombres ni textos de usuarios (el repositorio es público): solo conteos y sí/no.
import os, json, urllib.request, urllib.parse
T = os.environ['INSTAGRAM_TOKEN']; IG = '17841434579287403'; G = 'https://graph.facebook.com/v23.0'
def get(path, **p):
    p['access_token'] = T
    try:
        with urllib.request.urlopen(f'{G}/{path}?' + urllib.parse.urlencode(p), timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try: return {'error': json.loads(e.read()).get('error', {}).get('message', str(e))[:160]}
        except Exception: return {'error': str(e)[:160]}
out = {}
perm = get('me/permissions')
out['permisos_concedidos'] = sorted(x['permission'] for x in perm.get('data', []) if x.get('status') == 'granted') if 'data' in perm else perm
me = get('me', fields='id,name')
out['me_tipo'] = 'ok' if 'id' in me else me
pages = get('me/accounts', fields='id,name,instagram_business_account')
if 'data' in pages:
    out['paginas'] = len(pages['data'])
    out['pagina_con_networkexplicado'] = any((p.get('instagram_business_account') or {}).get('id') == IG for p in pages['data'])
else:
    out['paginas'] = pages
media = get(f'{IG}/media', fields='id,comments_count', limit=10)
out['media_ok'] = 'data' in media
if 'data' in media and media['data']:
    m = media['data'][0]['id']
    c = get(f'{m}/comments', fields='id,timestamp', limit=5)
    out['leer_comentarios'] = 'ok' if 'data' in c else c
conv = get(f'{IG}/conversations', platform='instagram', limit=1)
out['conversaciones_via_ig'] = 'ok' if 'data' in conv else conv
print(json.dumps(out, ensure_ascii=False, indent=1))
