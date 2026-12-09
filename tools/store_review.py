#!/usr/bin/env python3
"""App Store Connect, with the API key: the notes for the App Review team and the Content Rights answer,
then a read-only readiness check of version 1.0 (what is filled, what is missing). Nothing is submitted.

Usage: store_review.py <notes file> <report folder>   (also lists the latest builds and their processing state)
Env:   KEY_ID, ISSUER, KEY_FILE, BUNDLE_ID (default com.alzijapp.app)
"""
import json, os, sys, time

import jwt
import requests

API = 'https://api.appstoreconnect.apple.com/v1'
NOTES, OUT = sys.argv[1], sys.argv[2]
os.makedirs(OUT, exist_ok=True)
REPORT = {'started': time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime()), 'steps': []}
EDITABLE = {'PREPARE_FOR_SUBMISSION', 'DEVELOPER_REJECTED', 'REJECTED', 'METADATA_REJECTED', 'INVALID_BINARY'}
KEY = open(os.environ['KEY_FILE']).read()


def log(*a):
    s = ' '.join(str(x) for x in a)
    print(s, flush=True)
    REPORT['steps'].append(s)


def save(status):
    REPORT['status'] = status
    REPORT['finished'] = time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())
    json.dump(REPORT, open(os.path.join(OUT, 'report.json'), 'w'), ensure_ascii=False, indent=1)


def token():
    now = int(time.time())
    return jwt.encode({'iss': os.environ['ISSUER'], 'iat': now, 'exp': now + 900, 'aud': 'appstoreconnect-v1'},
                      KEY, algorithm='ES256', headers={'kid': os.environ['KEY_ID'], 'typ': 'JWT'})


def call(method, path, fatal=True, **kw):
    r = requests.request(method, API + path, headers={'Authorization': 'Bearer ' + token()}, timeout=60, **kw)
    if r.status_code >= 400:
        log('ERROR', method, path, r.status_code, r.text[:1200])
        if fatal:
            save('error'); sys.exit(1)
        return None
    return r.json() if r.text else {}


def main():
    notes = open(NOTES, encoding='utf-8').read().strip()
    log('notes:', len(notes), 'characters')
    if len(notes) > 4000:
        log('notes longer than 4000'); save('error'); sys.exit(1)
    app = call('GET', '/apps', params={'filter[bundleId]': os.environ.get('BUNDLE_ID') or 'com.alzijapp.app'})['data'][0]
    log('app', app['id'], 'contentRightsDeclaration =', app['attributes'].get('contentRightsDeclaration'))

    # Content Rights: the app contains third-party content (the muezzin's recorded adhan), used with his written permission
    if app['attributes'].get('contentRightsDeclaration') != 'USES_THIRD_PARTY_CONTENT':
        call('PATCH', '/apps/%s' % app['id'], json={'data': {'type': 'apps', 'id': app['id'],
             'attributes': {'contentRightsDeclaration': 'USES_THIRD_PARTY_CONTENT'}}})
        log('Content Rights set to USES_THIRD_PARTY_CONTENT')

    vers = call('GET', '/apps/%s/appStoreVersions' % app['id'], params={'filter[platform]': 'IOS', 'limit': 20})['data']
    ver = next(v for v in vers if v['attributes'].get('appStoreState') in EDITABLE)
    va = ver['attributes']
    log('version', va.get('versionString'), va.get('appStoreState'), 'copyright:', va.get('copyright'), 'release:', va.get('releaseType'))
    # release: manual — Hassan presses «Release» himself after Apple approves (9 Dec 2026)
    if va.get('releaseType') != 'MANUAL':
        call('PATCH', '/appStoreVersions/%s' % ver['id'], json={'data': {'type': 'appStoreVersions', 'id': ver['id'], 'attributes': {'releaseType': 'MANUAL'}}})
        log('release type set to MANUAL')
    log('release type now:', call('GET', '/appStoreVersions/%s' % ver['id'])['data']['attributes'].get('releaseType'))

    # notes for the reviewer
    rd = call('GET', '/appStoreVersions/%s/appStoreReviewDetail' % ver['id'], fatal=False)
    rd = rd and rd.get('data')
    if rd:
        a = rd['attributes']
        log('review detail before:', {k: (a.get(k) if k != 'notes' else len(a.get(k) or '')) for k in
            ('contactFirstName', 'contactLastName', 'demoAccountRequired', 'notes')}, '(phone/email present: %s/%s)' %
            (bool(a.get('contactPhone')), bool(a.get('contactEmail'))))
        call('PATCH', '/appStoreReviewDetails/%s' % rd['id'], json={'data': {'type': 'appStoreReviewDetails', 'id': rd['id'],
             'attributes': {'notes': notes, 'demoAccountRequired': False}}})
    else:
        rd = call('POST', '/appStoreReviewDetails', json={'data': {'type': 'appStoreReviewDetails',
                  'attributes': {'notes': notes, 'demoAccountRequired': False},
                  'relationships': {'appStoreVersion': {'data': {'type': 'appStoreVersions', 'id': ver['id']}}}}})['data']
        log('review detail created (contact name/phone/email still to be filled in App Store Connect)')
    back = call('GET', '/appStoreReviewDetails/%s' % rd['id'])['data']['attributes']
    log('notes stored:', 'identical' if (back.get('notes') or '').strip() == notes else 'DIFFERENT')

    # read-only readiness check
    log('--- readiness ---')
    b = call('GET', '/appStoreVersions/%s/build' % ver['id'], fatal=False)
    bd = b and b.get('data')
    log('build attached:', (bd['attributes'].get('version') + ' uploaded ' + str(bd['attributes'].get('uploadedDate'))) if bd else 'NONE')
    builds = call('GET', '/builds', params={'filter[app]': app['id'], 'sort': '-uploadedDate', 'limit': 5}, fatal=False)
    for x in (builds or {}).get('data', []):
        xa = x['attributes']
        log('  build', xa.get('version'), xa.get('processingState'), 'uploaded', xa.get('uploadedDate'), 'expires', xa.get('expirationDate'), 'expired', xa.get('expired'))
    for l in call('GET', '/appStoreVersions/%s/appStoreVersionLocalizations' % ver['id'])['data']:
        la = l['attributes']
        n = len(call('GET', '/appStoreVersionLocalizations/%s/appScreenshotSets' % l['id'])['data'])
        log('page', la['locale'], {k: len(la.get(k) or '') for k in ('description', 'keywords', 'promotionalText', 'supportUrl', 'marketingUrl', 'whatsNew')}, 'screenshot sets:', n)
    infos = call('GET', '/apps/%s/appInfos' % app['id'])['data']
    for i in infos:
        ia = i['attributes']
        log('appInfo', ia.get('appStoreState') or ia.get('state'), 'age rating:', ia.get('appStoreAgeRating'))
        for l in call('GET', '/appInfos/%s/appInfoLocalizations' % i['id'])['data']:
            la = l['attributes']
            log('  info', la['locale'], 'name:', la.get('name'), '| subtitle:', la.get('subtitle'), '| privacy:', la.get('privacyPolicyUrl'))
    save('ok')


if __name__ == '__main__':
    main()
