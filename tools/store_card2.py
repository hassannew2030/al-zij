#!/usr/bin/env python3
"""App Store Connect, with the API key (no Apple Account sign-in): replace screenshot 2 (the alerts card) in the
6.3" set of the Arabic and the English page with the re-shot card (the talking clock now speaks with the phone's voice).

Usage: store_card2.py <Arabic PNG> <English PNG> <report folder>
Env:   KEY_ID, ISSUER, KEY_FILE, BUNDLE_ID (default com.alzijapp.app)

Safe order for each language: upload the new card first; only when Apple reports it COMPLETE, put it in place 2,
then delete the old card 2 and check the final order. If anything fails before that, the old card stays.
A set that does not hold exactly 8 screenshots is left untouched. Nothing is submitted for review.
"""
import hashlib, json, os, sys, time

import jwt
import requests

API = 'https://api.appstoreconnect.apple.com/v1'
AR_PNG, EN_PNG, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
REPORT = {'started': time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()), 'steps': []}
EDITABLE = {'PREPARE_FOR_SUBMISSION', 'DEVELOPER_REJECTED', 'REJECTED', 'METADATA_REJECTED', 'INVALID_BINARY'}
SHOT_TYPE = 'APP_IPHONE_61'
KEY = open(os.environ['KEY_FILE']).read()


def log(*a):
    s = ' '.join(str(x) for x in a)
    print(s, flush=True)
    REPORT['steps'].append(s)


def save(status):
    REPORT['status'] = status
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())
    with open(os.path.join(OUT, 'report.json'), 'w') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=1)


def token():
    now = int(time.time())
    return jwt.encode({'iss': os.environ['ISSUER'], 'iat': now, 'exp': now + 900, 'aud': 'appstoreconnect-v1'},
                      KEY, algorithm='ES256', headers={'kid': os.environ['KEY_ID'], 'typ': 'JWT'})


def call(method, path, fatal=True, **kw):
    url = path if path.startswith('http') else API + path
    r = requests.request(method, url, headers={'Authorization': 'Bearer ' + token()}, timeout=60, **kw)
    if r.status_code >= 400:
        log('ERROR', method, path, r.status_code, r.text[:1500])
        if fatal:
            save('error'); sys.exit(1)
        return None
    return r.json() if r.text else {}


def order(sid):
    return [x['id'] for x in call('GET', '/appScreenshotSets/%s/relationships/appScreenshots' % sid)['data']]


def upload(sid, path, name):
    data = open(path, 'rb').read()
    shot = call('POST', '/appScreenshots', json={'data': {'type': 'appScreenshots',
           'attributes': {'fileName': name, 'fileSize': len(data)},
           'relationships': {'appScreenshotSet': {'data': {'type': 'appScreenshotSets', 'id': sid}}}}})['data']
    for op in shot['attributes']['uploadOperations']:
        part = data[op['offset']:op['offset'] + op['length']]
        h = {x['name']: x['value'] for x in op.get('requestHeaders', [])}
        r = requests.request(op['method'], op['url'], headers=h, data=part, timeout=120)
        if r.status_code >= 400:
            log('ERROR part upload', name, r.status_code, r.text[:500]); return None
    call('PATCH', '/appScreenshots/%s' % shot['id'], json={'data': {'type': 'appScreenshots', 'id': shot['id'],
         'attributes': {'uploaded': True, 'sourceFileChecksum': hashlib.md5(data).hexdigest()}}})
    log('  uploaded', os.path.basename(path), len(data), 'bytes', shot['id'])
    return shot['id']


def replace_card2(loc, path, tag):
    log('%s (%s):' % (tag, loc['attributes']['locale']))
    sets = call('GET', '/appStoreVersionLocalizations/%s/appScreenshotSets' % loc['id'])['data']
    s = next((x for x in sets if x['attributes']['screenshotDisplayType'] == SHOT_TYPE), None)
    if not s:
        log('  no', SHOT_TYPE, 'set — left untouched'); return 1
    sid = s['id']; ids = order(sid)
    log('  set', sid, 'holds', len(ids))
    if len(ids) != 8:
        log('  not 8 screenshots — left untouched'); return 1
    old = ids[1]
    new = upload(sid, path, 'alzij-%s-2.png' % tag)
    if not new:
        return 1
    st = {}
    for _ in range(60):
        a = call('GET', '/appScreenshots/%s' % new)['data']['attributes']; st = a.get('assetDeliveryState') or {}
        if st.get('state') in ('COMPLETE', 'FAILED'):
            break
        time.sleep(5)
    log('  new card', st.get('state'), st.get('errors') or '')
    if st.get('state') != 'COMPLETE':
        log('  the old card 2 stays'); return 1
    t = (a.get('imageAsset') or {}).get('templateUrl')
    if t:
        r = requests.get(t.replace('{w}', '300').replace('{h}', '652').replace('{f}', 'png'), timeout=60)
        if r.ok:
            open(os.path.join(OUT, 'stored-%s-2.png' % tag), 'wb').write(r.content)
    want = [ids[0], new] + ids[2:] + [old]          # new card in place 2, the old one last until it is deleted
    call('PATCH', '/appScreenshotSets/%s/relationships/appScreenshots' % sid, json={'data': [{'type': 'appScreenshots', 'id': i} for i in want]})
    call('DELETE', '/appScreenshots/%s' % old)
    log('  old card 2 deleted', old)
    final = order(sid); intended = [ids[0], new] + ids[2:]
    log('  order in the store:', 'as intended (8, the new card in place 2)' if final == intended else final)
    return 0 if final == intended else 1


def main():
    bundle = os.environ.get('BUNDLE_ID') or 'com.alzijapp.app'
    for p in (AR_PNG, EN_PNG):
        if not os.path.exists(p):
            log('missing', p); save('error'); sys.exit(1)
    app = call('GET', '/apps', params={'filter[bundleId]': bundle})['data'][0]
    log('app:', app['id'], app['attributes'].get('name'))
    vers = call('GET', '/apps/%s/appStoreVersions' % app['id'], params={'filter[platform]': 'IOS', 'limit': 20})['data']
    ver = next((v for v in vers if v['attributes'].get('appStoreState') in EDITABLE), None)
    if not ver:
        log('no editable App Store version'); save('error'); sys.exit(1)
    log('version', ver['attributes'].get('versionString'), ver['attributes'].get('appStoreState'))
    locs = call('GET', '/appStoreVersions/%s/appStoreVersionLocalizations' % ver['id'])['data']
    ar = next((l for l in locs if l['attributes']['locale'].lower().startswith('ar')), None)
    en = next((l for l in locs if l['attributes']['locale'] == 'en-US'), None)
    bad = 0
    bad += replace_card2(ar, AR_PNG, 'ar') if ar else 1
    bad += replace_card2(en, EN_PNG, 'en') if en else 1
    save('ok' if not bad else 'some-failed')
    sys.exit(0 if not bad else 1)


if __name__ == '__main__':
    main()
