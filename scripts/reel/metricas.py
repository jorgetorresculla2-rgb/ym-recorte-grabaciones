#!/usr/bin/env python3
"""Métricas de los reels publicados en @networkexplicado -> reels/salida/metricas.json (solo datos de la propia cuenta)."""
import json, os, time, urllib.request, urllib.parse
T = os.environ['INSTAGRAM_TOKEN']; IG = os.environ.get('IG_USER_ID', '17841434579287403'); G = 'https://graph.facebook.com/v23.0'
def get(path, **p):
    p['access_token'] = T
    try:
        with urllib.request.urlopen(f'{G}/{path}?' + urllib.parse.urlencode(p), timeout=60) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e:
        try: msg = json.loads(e.read() or b'{}').get('error', {}).get('message', str(e.code))
        except Exception: msg = str(e.code)
        return {'error': msg[:200]}
cuenta = get(IG, fields='username,followers_count,media_count')
media = get(f'{IG}/media', fields='id,caption,timestamp,permalink,like_count,comments_count,media_product_type', limit=50)
filas = []
for m in media.get('data', []):
    ins = get(f"{m['id']}/insights", metric='views,reach,shares,saved,total_interactions,ig_reels_avg_watch_time')
    met = {x['name']: (x.get('values') or [{}])[0].get('value') for x in ins.get('data', [])} if 'data' in ins else {'insights_error': ins.get('error')}
    filas.append({'fecha': m.get('timestamp'), 'enlace': m.get('permalink'), 'titulo': (m.get('caption') or '').split('\n')[0][:120],
                  'likes': m.get('like_count'), 'comentarios': m.get('comments_count'), **met})
os.makedirs('reels/salida', exist_ok=True)
json.dump({'actualizado': time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime()), 'cuenta': cuenta, 'error_media': media.get('error'), 'reels': filas},
          open('reels/salida/metricas.json', 'w'), ensure_ascii=False, indent=1)
print('reels:', len(filas))
