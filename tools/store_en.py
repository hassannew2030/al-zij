#!/usr/bin/env python3
"""App Store Connect, with the API key (no Apple Account sign-in):
  1. add the English (U.S.) localization — app info (name, subtitle, privacy URL) and the version page
     (description, keywords, promotional text, support and marketing URLs) — only if it does not exist yet;
  2. upload the 8 English screenshots into the English 6.3" set — only if that set is empty;
  3. add the Arabic card 8 (the meaning card) after the 7 Arabic screenshots — only if the set holds exactly 7.

Usage: store_en.py <English PNG folder> <Arabic card 8 PNG> <report folder>
Env:   KEY_ID, ISSUER, KEY_FILE, BUNDLE_ID (default com.alzijapp.app)

Nothing is deleted, nothing is submitted for review, existing texts are never overwritten.
"""
import glob, hashlib, json, os, sys, time

import jwt
import requests

API = 'https://api.appstoreconnect.apple.com/v1'
EN_DIR, AR8, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)
REPORT = {'started': time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()), 'steps': []}
EDITABLE = {'PREPARE_FOR_SUBMISSION', 'DEVELOPER_REJECTED', 'REJECTED', 'METADATA_REJECTED', 'INVALID_BINARY'}
SHOT_TYPE = 'APP_IPHONE_61'
LOCALE = 'en-US'

TEXT = {
    'name': 'Al-Zij — الزيج',
    'subtitle': 'Prayer times, adhan and Qibla',
    'privacyPolicyUrl': 'https://alzijapp.com/privacy/',
    'keywords': 'umm al-qura,no ads,salah,salat,namaz,azan,athan,muslim,hijri,calendar,ramadan,fajr,iqama,saudi,ksa',
    'promotionalText': 'Prayer times matching the official Umm al-Qura calendar in Saudi Arabia, and adhan alerts that reach you with the phone locked. Free, no ads, no sign-up, works offline.',
    'description': (
        "Al-Zij is a prayer-times app and website (alzijapp.com): prayer times matching the official Umm al-Qura calendar in Saudi Arabia, "
        "and calculated with each country's official method elsewhere · alerts before the adhan, at the adhan and for the iqama · "
        "Qibla direction by compass · Hijri and Gregorian calendars with a date converter and full monthly timetables · the Moon and the Sun.\n"
        "All computed with precise astronomy on your phone, working online and offline. In Arabic and English, on iPhone and computer.\n"
        "Your privacy is complete: no account, no sign-up, no tracking, no ads, and we never ask your name or age. Every calculation happens "
        "on your phone, your location is never sent to us, and we collect and sell no data.\n"
        "Contact: alzijapp@gmail.com — completely free."),
    'supportUrl': 'https://alzijapp.com/support/',
    'marketingUrl': 'https://alzijapp.com/',
}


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


def call(method, path, fatal=True, **kw):
    url = path if path.startswith('http') else API + path
    r = requests.request(method, url, headers={'Authorization': 'Bearer ' + token()}, timeout=60, **kw)
    if r.status_code >= 400:
        log('ERROR', method, path, r.status_code, r.text[:1500])
        if fatal:
            save('error'); sys.exit(1)
        return None
    return r.json() if r.text else {}


def shot_set(loc_id):
    """Return (set id or None, list of screenshot ids in order) for the 6.3" set of a localization."""
    sets = call('GET', '/appStoreVersionLocalizations/%s/appScreenshotSets' % loc_id)['data']
    for s in sets:
        log('  set', s['attributes']['screenshotDisplayType'])
        if s['attributes']['screenshotDisplayType'] == SHOT_TYPE:
            ids = [x['id'] for x in call('GET', '/appScreenshotSets/%s/relationships/appScreenshots' % s['id'])['data']]
            return s['id'], ids
    return None, []


def new_set(loc_id):
    sid = call('POST', '/appScreenshotSets', json={'data': {'type': 'appScreenshotSets',
          'attributes': {'screenshotDisplayType': SHOT_TYPE},
          'relationships': {'appStoreVersionLocalization': {'data': {'type': 'appStoreVersionLocalizations', 'id': loc_id}}}}})['data']['id']
    log('  created set', SHOT_TYPE, sid)
    return sid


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
            log('ERROR part upload', name, r.status_code, r.text[:500]); save('error'); sys.exit(1)
    call('PATCH', '/appScreenshots/%s' % shot['id'], json={'data': {'type': 'appScreenshots', 'id': shot['id'],
         'attributes': {'uploaded': True, 'sourceFileChecksum': hashlib.md5(data).hexdigest()}}})
    log('  uploaded', os.path.basename(path), len(data), 'bytes', shot['id'])
    return shot['id']


def wait_and_order(sid, ids, tag):
    final = {}
    for _ in range(60):
        final = {i: call('GET', '/appScreenshots/%s' % i)['data']['attributes'] for i in ids}
        if all(a.get('assetDeliveryState', {}).get('state') in ('COMPLETE', 'FAILED') for a in final.values()):
            break
        time.sleep(5)
    bad = 0
    for n, i in enumerate(ids, 1):
        a = final[i]; st = a.get('assetDeliveryState', {})
        log('  %s screenshot' % tag, n, st.get('state'), st.get('errors') or '')
        if st.get('state') != 'COMPLETE':
            bad += 1; continue
        t = (a.get('imageAsset') or {}).get('templateUrl')
        if t:
            r = requests.get(t.replace('{w}', '300').replace('{h}', '652').replace('{f}', 'png'), timeout=60)
            if r.ok:
                open(os.path.join(OUT, 'stored-%s-%d.png' % (tag, n)), 'wb').write(r.content)
    call('PATCH', '/appScreenshotSets/%s/relationships/appScreenshots' % sid,
         json={'data': [{'type': 'appScreenshots', 'id': i} for i in ids]})
    order = [x['id'] for x in call('GET', '/appScreenshotSets/%s/relationships/appScreenshots' % sid)['data']]
    log('  %s order in the store:' % tag, 'as intended (1…%d)' % len(ids) if order == ids else order)
    return bad


def main():
    bundle = os.environ.get('BUNDLE_ID') or 'com.alzijapp.app'
    en_files = sorted(glob.glob(os.path.join(EN_DIR, '*.png')), key=lambda p: int(os.path.basename(p).split('-')[0]))
    log('English images:', [os.path.basename(f) for f in en_files])
    if len(en_files) != 8 or not os.path.exists(AR8):
        log('expected 8 English images and the Arabic card 8'); save('error'); sys.exit(1)

    app = call('GET', '/apps', params={'filter[bundleId]': bundle})['data'][0]
    log('app:', app['id'], app['attributes'].get('name'), 'primary', app['attributes'].get('primaryLocale'))

    # 1a. app info localization (name, subtitle, privacy URL)
    infos = call('GET', '/apps/%s/appInfos' % app['id'])['data']
    for i in infos:
        log('appInfo', i['id'], i['attributes'].get('appStoreState') or i['attributes'].get('state'))
    info = next((i for i in infos if (i['attributes'].get('appStoreState') or i['attributes'].get('state')) in EDITABLE | {'PREPARE_FOR_SUBMISSION'}), infos[0])
    ilocs = call('GET', '/appInfos/%s/appInfoLocalizations' % info['id'])['data']
    log('app info localizations:', [l['attributes']['locale'] for l in ilocs])
    if any(l['attributes']['locale'] == LOCALE for l in ilocs):
        log('English app info exists — left as it is')
    else:
        r = call('POST', '/appInfoLocalizations', json={'data': {'type': 'appInfoLocalizations',
                 'attributes': {'locale': LOCALE, 'name': TEXT['name'], 'subtitle': TEXT['subtitle'], 'privacyPolicyUrl': TEXT['privacyPolicyUrl']},
                 'relationships': {'appInfo': {'data': {'type': 'appInfos', 'id': info['id']}}}}})
        log('created English app info', r['data']['id'])

    # 1b. version page
    vers = call('GET', '/apps/%s/appStoreVersions' % app['id'], params={'filter[platform]': 'IOS', 'limit': 20})['data']
    ver = next((v for v in vers if v['attributes'].get('appStoreState') in EDITABLE), None)
    if not ver:
        log('no editable App Store version'); save('error'); sys.exit(1)
    log('version', ver['attributes'].get('versionString'), ver['attributes'].get('appStoreState'), ver['id'])
    locs = call('GET', '/appStoreVersions/%s/appStoreVersionLocalizations' % ver['id'])['data']
    log('version localizations:', [l['attributes']['locale'] for l in locs])
    en = next((l for l in locs if l['attributes']['locale'] == LOCALE), None)
    if en:
        at = en['attributes']
        log('English version page exists:', {k: (len(at.get(k) or '')) for k in ('description', 'keywords', 'promotionalText', 'supportUrl', 'marketingUrl')}, 'characters')
        fill = {k: TEXT[k] for k in ('description', 'keywords', 'promotionalText', 'supportUrl', 'marketingUrl') if not (at.get(k) or '').strip()}
        if fill:
            call('PATCH', '/appStoreVersionLocalizations/%s' % en['id'], json={'data': {'type': 'appStoreVersionLocalizations', 'id': en['id'], 'attributes': fill}})
            log('filled the empty English fields:', sorted(fill))
        else:
            log('all English fields already hold text — left as they are')
    else:
        en = call('POST', '/appStoreVersionLocalizations', json={'data': {'type': 'appStoreVersionLocalizations',
                  'attributes': {'locale': LOCALE, 'description': TEXT['description'], 'keywords': TEXT['keywords'],
                                 'promotionalText': TEXT['promotionalText'], 'supportUrl': TEXT['supportUrl'], 'marketingUrl': TEXT['marketingUrl']},
                  'relationships': {'appStoreVersion': {'data': {'type': 'appStoreVersions', 'id': ver['id']}}}}})['data']
        log('created English version page', en['id'])
    ar = next((l for l in locs if l['attributes']['locale'].lower().startswith('ar')), None)

    bad = 0
    # 2. English screenshots
    log('English screenshots:')
    sid, have = shot_set(en['id'])
    if have:
        log('  the English set already holds', len(have), '— left untouched')
    else:
        sid = sid or new_set(en['id'])
        ids = [upload(sid, f, 'alzij-en-%d.png' % n) for n, f in enumerate(en_files, 1)]
        bad += wait_and_order(sid, ids, 'en')

    # 3. Arabic card 8
    log('Arabic card 8:')
    if not ar:
        log('  no Arabic localization'); bad += 1
    else:
        sid, have = shot_set(ar['id'])
        if len(have) != 7:
            log('  the Arabic set holds', len(have), '(not 7) — left untouched')
        else:
            new = upload(sid, AR8, 'alzij-8.png')
            bad += wait_and_order(sid, have + [new], 'ar')

    save('ok' if not bad else 'some-failed')
    sys.exit(0 if not bad else 1)


if __name__ == '__main__':
    main()
