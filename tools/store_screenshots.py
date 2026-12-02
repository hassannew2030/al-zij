#!/usr/bin/env python3
"""Upload the store screenshots to App Store Connect with the API key (no Apple Account sign-in).

Usage: store_screenshots.py <folder of PNGs> <report folder>
Env:   KEY_ID, ISSUER, KEY_FILE (the .p8), BUNDLE_ID (default com.alzijapp.app),
       SHOT_TYPE (default APP_IPHONE_61 = the 6.3" medium Dynamic Island slot, 1206×2622)

Safe by design:
  · only the app's editable version (PREPARE_FOR_SUBMISSION and the other pre-review states) is touched;
  · only an existing Arabic localization is used — none is created;
  · a screenshot set that already holds screenshots is left as it is (nothing is ever deleted) and the run stops;
  · everything it did is written to <report folder>/report.json plus a small copy of each image as Apple stored it.
"""
import glob, hashlib, json, os, sys, time

import jwt
import requests

API = 'https://api.appstoreconnect.apple.com/v1'
SRC, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
REPORT = {'started': time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()), 'steps': []}
EDITABLE = {'PREPARE_FOR_SUBMISSION', 'DEVELOPER_REJECTED', 'REJECTED', 'METADATA_REJECTED', 'INVALID_BINARY'}


def log(*a):
    s = ' '.join(str(x) for x in a)
    print(s, flush=True)
    REPORT['steps'].append(s)


def save(status):
    REPORT['status'] = status
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())
    with open(os.path.join(OUT, 'report.json'), 'w') as f:
        json.dump(REPORT, f, ensure_ascii=False, indent=1)


KEY = open(os.environ['KEY_FILE']).read()


def token():
    now = int(time.time())
    return jwt.encode({'iss': os.environ['ISSUER'], 'iat': now, 'exp': now + 900, 'aud': 'appstoreconnect-v1'},
                      KEY, algorithm='ES256', headers={'kid': os.environ['KEY_ID'], 'typ': 'JWT'})


def call(method, path, **kw):
    url = path if path.startswith('http') else API + path
    r = requests.request(method, url, headers={'Authorization': 'Bearer ' + token()}, timeout=60, **kw)
    if r.status_code >= 400:
        log('ERROR', method, path, r.status_code, r.text[:1500])
        save('error')
        sys.exit(1)
    return r.json() if r.text else {}


def main():
    bundle = os.environ.get('BUNDLE_ID') or 'com.alzijapp.app'
    shot_type = os.environ.get('SHOT_TYPE') or 'APP_IPHONE_61'
    files = sorted(glob.glob(os.path.join(SRC, '*.png')), key=lambda p: int(os.path.basename(p).split('-')[0]))
    log('images:', len(files), [os.path.basename(f) for f in files])
    if len(files) != 7:
        log('expected 7 images'); save('error'); sys.exit(1)

    apps = call('GET', '/apps', params={'filter[bundleId]': bundle})['data']
    if not apps:
        log('no app with bundle id', bundle); save('error'); sys.exit(1)
    app = apps[0]
    log('app:', app['id'], app['attributes'].get('name'), 'primary locale', app['attributes'].get('primaryLocale'))

    vers = call('GET', '/apps/%s/appStoreVersions' % app['id'], params={'filter[platform]': 'IOS', 'limit': 20})['data']
    for v in vers:
        log('version', v['attributes'].get('versionString'), v['attributes'].get('appStoreState'), v['attributes'].get('appVersionState'))
    ed = [v for v in vers if v['attributes'].get('appStoreState') in EDITABLE]
    if not ed:
        log('no editable App Store version'); save('error'); sys.exit(1)
    ver = ed[0]
    log('using version', ver['attributes'].get('versionString'), ver['id'])

    locs = call('GET', '/appStoreVersions/%s/appStoreVersionLocalizations' % ver['id'])['data']
    log('localizations:', [l['attributes']['locale'] for l in locs])
    ar = [l for l in locs if l['attributes']['locale'].lower().startswith('ar')]
    if not ar:
        log('no Arabic localization on this version — nothing uploaded'); save('no-arabic'); sys.exit(1)
    loc = ar[0]
    log('using localization', loc['attributes']['locale'], loc['id'])

    sets = call('GET', '/appStoreVersionLocalizations/%s/appScreenshotSets' % loc['id'],
                params={'include': 'appScreenshots', 'limit': 50})
    sid = None
    for s in sets['data']:
        n = len(s.get('relationships', {}).get('appScreenshots', {}).get('data', []) or [])
        log('existing set', s['attributes']['screenshotDisplayType'], 'screenshots:', n)
        if s['attributes']['screenshotDisplayType'] == shot_type:
            if n:
                log('the', shot_type, 'set already holds', n, 'screenshots — left untouched, nothing uploaded')
                save('set-not-empty'); sys.exit(1)
            sid = s['id']
    if not sid:
        sid = call('POST', '/appScreenshotSets', json={'data': {'type': 'appScreenshotSets',
              'attributes': {'screenshotDisplayType': shot_type},
              'relationships': {'appStoreVersionLocalization': {'data': {'type': 'appStoreVersionLocalizations', 'id': loc['id']}}}}})['data']['id']
        log('created set', shot_type, sid)

    ids = []
    for i, f in enumerate(files, 1):
        data = open(f, 'rb').read()
        name = 'alzij-%d.png' % i
        shot = call('POST', '/appScreenshots', json={'data': {'type': 'appScreenshots',
               'attributes': {'fileName': name, 'fileSize': len(data)},
               'relationships': {'appScreenshotSet': {'data': {'type': 'appScreenshotSets', 'id': sid}}}}})['data']
        for op in shot['attributes']['uploadOperations']:
            part = data[op['offset']:op['offset'] + op['length']]
            h = {x['name']: x['value'] for x in op.get('requestHeaders', [])}
            r = requests.request(op['method'], op['url'], headers=h, data=part, timeout=120)
            if r.status_code >= 400:
                log('ERROR part upload', name, r.status_code, r.text[:500]); save('error'); sys.exit(1)
        call('PATCH', '/appScreenshots/%s' % shot['id'], json={'data': {'type': 'appScreenshots', 'id': shot['id'],
             'attributes': {'uploaded': True, 'sourceFileChecksum': hashlib.md5(data).hexdigest()}}})
        ids.append(shot['id'])
        log('uploaded', i, os.path.basename(f), len(data), 'bytes', shot['id'])

    # wait until Apple has processed each one
    final = {}
    for _ in range(60):
        final = {i: call('GET', '/appScreenshots/%s' % i)['data']['attributes'] for i in ids}
        states = [a.get('assetDeliveryState', {}).get('state') for a in final.values()]
        if all(s in ('COMPLETE', 'FAILED') for s in states):
            break
        time.sleep(5)
    bad = 0
    for n, i in enumerate(ids, 1):
        a = final[i]; st = a.get('assetDeliveryState', {})
        log('screenshot', n, st.get('state'), st.get('errors') or '', (a.get('imageAsset') or {}).get('width'), (a.get('imageAsset') or {}).get('height'))
        if st.get('state') != 'COMPLETE':
            bad += 1
            continue
        t = (a.get('imageAsset') or {}).get('templateUrl')
        if t:
            u = t.replace('{w}', '300').replace('{h}', '652').replace('{f}', 'png')
            r = requests.get(u, timeout=60)
            if r.ok:
                open(os.path.join(OUT, 'stored-%d.png' % n), 'wb').write(r.content)

    # keep the order 1…7
    call('PATCH', '/appScreenshotSets/%s/relationships/appScreenshots' % sid,
         json={'data': [{'type': 'appScreenshots', 'id': i} for i in ids]})
    order = [x['id'] for x in call('GET', '/appScreenshotSets/%s/relationships/appScreenshots' % sid)['data']]
    log('order in the store:', 'as uploaded (1…7)' if order == ids else order)
    save('ok' if not bad else 'some-failed')
    sys.exit(0 if not bad else 1)


if __name__ == '__main__':
    main()
