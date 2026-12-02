#!/usr/bin/env python3
"""Read-only: write what App Store Connect holds now for the editable version (texts, links, copyright, app info)
to <report folder>/texts.json, so it can be compared with docs/store/نصوص-المتجرين.md. Changes nothing.

Usage: store_texts_check.py <report folder>
Env:   KEY_ID, ISSUER, KEY_FILE, BUNDLE_ID (default com.alzijapp.app)
"""
import json, os, sys, time

import jwt
import requests

API = 'https://api.appstoreconnect.apple.com/v1'
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
KEY = open(os.environ['KEY_FILE']).read()


def token():
    now = int(time.time())
    return jwt.encode({'iss': os.environ['ISSUER'], 'iat': now, 'exp': now + 900, 'aud': 'appstoreconnect-v1'},
                      KEY, algorithm='ES256', headers={'kid': os.environ['KEY_ID'], 'typ': 'JWT'})


def get(path, **params):
    r = requests.get(API + path, headers={'Authorization': 'Bearer ' + token()}, params=params, timeout=60)
    if r.status_code >= 400:
        return {'error': r.status_code, 'text': r.text[:800]}
    return r.json()


rep = {'read_at': time.strftime('%Y-%m-%d %H:%M:%S UTC', time.gmtime())}
app = get('/apps', **{'filter[bundleId]': os.environ.get('BUNDLE_ID') or 'com.alzijapp.app'})['data'][0]
rep['app'] = {'id': app['id'], **{k: app['attributes'].get(k) for k in ('name', 'primaryLocale', 'contentRightsDeclaration')}}

infos = get('/apps/%s/appInfos' % app['id']).get('data', [])
rep['appInfos'] = []
for i in infos:
    locs = get('/appInfos/%s/appInfoLocalizations' % i['id']).get('data', [])
    cats = {}
    for rel in ('primaryCategory', 'secondaryCategory'):
        d = get('/appInfos/%s/%s' % (i['id'], rel)).get('data')
        cats[rel] = d and d.get('id')
    rep['appInfos'].append({'state': i['attributes'].get('appStoreState') or i['attributes'].get('state'),
                            'ageRating': i['attributes'].get('appStoreAgeRating'), **cats,
                            'localizations': [{k: l['attributes'].get(k) for k in
                                               ('locale', 'name', 'subtitle', 'privacyPolicyUrl', 'privacyChoicesUrl', 'privacyPolicyText')}
                                              for l in locs]})

vers = get('/apps/%s/appStoreVersions' % app['id'], **{'filter[platform]': 'IOS'}).get('data', [])
rep['versions'] = []
for v in vers:
    a = v['attributes']
    locs = get('/appStoreVersions/%s/appStoreVersionLocalizations' % v['id']).get('data', [])
    build = get('/appStoreVersions/%s/build' % v['id']).get('data')
    review = get('/appStoreVersions/%s/appStoreReviewDetail' % v['id']).get('data')
    rep['versions'].append({
        'version': a.get('versionString'), 'state': a.get('appStoreState'), 'copyright': a.get('copyright'),
        'releaseType': a.get('releaseType'), 'build': build and build.get('attributes', {}).get('version'),
        'review': review and {k: review['attributes'].get(k) for k in ('contactFirstName', 'contactLastName', 'demoAccountRequired', 'notes')},
        'localizations': [{k: l['attributes'].get(k) for k in
                           ('locale', 'promotionalText', 'description', 'keywords', 'supportUrl', 'marketingUrl', 'whatsNew')}
                          for l in locs]})

with open(os.path.join(OUT, 'texts.json'), 'w') as f:
    json.dump(rep, f, ensure_ascii=False, indent=1)
print(json.dumps(rep, ensure_ascii=False, indent=1)[:3000])
