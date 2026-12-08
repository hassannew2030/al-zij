#!/usr/bin/env python3
"""Is the clock Al-Zij trusts right? Al-Zij checks the phone's clock against alzijapp.com's server time (the Date header of
version.json?zclock=…, see zijTime in index.html). This checks that server time itself against Apple's and Google's time.
Nothing about any user is involved.

Method, per HTTPS server: 12 requests spread over the fractions of a second. A Date header D (whole seconds) received between
t0 and t1 on this machine's clock means: server − machine lies within [D − t1, D + 1 − t0]. The intersection of all answers is
the bound (an empty intersection = a Date that was not written when the answer was sent, e.g. from a cache).
NTP (time.apple.com, time.google.com) gives this machine's own error to the millisecond; without NTP, Apple's and Google's
HTTPS Date headers are the reference.

Result: alzijapp.com − true time, as an interval in seconds. Exit 1 (GitHub emails the owner) only when the whole interval
lies beyond ±LIMIT seconds; a bound too wide to decide is «unclear» and is only logged.

Usage: clock_watch.py <out.json> <out-line.csv>
"""
import calendar, http.client, json, random, statistics, string, sys, time

LIMIT = 2.0
SITE = ('alzijapp.com', lambda: '/version.json?zclock=' + ''.join(random.choices(string.ascii_lowercase + string.digits, k=10)), 'GET')
HTTPS = {'alzijapp.com': SITE,
         'apple': ('www.apple.com', lambda: '/', 'HEAD'),
         'google': ('www.google.com', lambda: '/generate_204', 'HEAD')}
NTP = ['time.apple.com', 'time.google.com']


def https_bound(host, path, method, n=12, gap=0.37):
    lo, hi, rtts, errs = -1e9, 1e9, [], []
    conn = None
    for i in range(n):
        try:
            if conn is None:
                conn = http.client.HTTPSConnection(host, timeout=8)
                conn.connect()
            t0 = time.time()
            conn.request(method, path(), headers={'Cache-Control': 'no-cache', 'Pragma': 'no-cache', 'User-Agent': 'alzij-clock-watch'})
            r = conn.getresponse()
            t1 = time.time()
            r.read()
            d = r.getheader('Date')
            if not d:
                errs.append('no Date header'); continue
            D = calendar.timegm(time.strptime(d, '%a, %d %b %Y %H:%M:%S GMT'))
            lo, hi = max(lo, D - t1), min(hi, D + 1 - t0)
            rtts.append(round(t1 - t0, 3))
        except Exception as e:
            errs.append(type(e).__name__ + ': ' + str(e)[:120]); conn = None
        time.sleep(gap)
    if not rtts:
        return {'ok': False, 'errors': errs[:3]}
    out = {'ok': lo <= hi, 'lo': round(lo, 3), 'hi': round(hi, 3), 'samples': len(rtts), 'rtt_min': min(rtts), 'rtt_median': statistics.median(rtts)}
    if errs: out['errors'] = errs[:3]
    if lo > hi: out['note'] = 'inconsistent Date headers (not written at sending)'
    return out


def ntp_offsets():
    res = {}
    try:
        import ntplib
    except Exception as e:
        return {'error': 'ntplib missing: ' + str(e)}
    c = ntplib.NTPClient()
    for h in NTP:
        best = None
        for _ in range(4):
            try:
                r = c.request(h, version=3, timeout=3)
                if best is None or r.delay < best.delay: best = r
            except Exception as e:
                res.setdefault('errors', []).append(h + ': ' + type(e).__name__)
            time.sleep(0.3)
        if best is not None:
            res[h] = {'offset': round(best.offset, 4), 'delay': round(best.delay, 4)}   # offset = true time − this machine
    return res


def main():
    out_json, out_csv = sys.argv[1], sys.argv[2]
    rep = {'utc': time.strftime('%Y-%m-%d %H:%M:%S', time.gmtime()), 'limit_s': LIMIT}
    rep['ntp'] = ntp_offsets()
    rep['https'] = {k: https_bound(*v) for k, v in HTTPS.items()}
    s = rep['https']['alzijapp.com']
    offs = [v['offset'] for k, v in rep['ntp'].items() if isinstance(v, dict) and 'offset' in v]
    if s.get('ok') and offs:
        m = statistics.median(offs)   # this machine's error: true − machine
        lo, hi, ref = s['lo'] - m, s['hi'] - m, 'NTP (' + ', '.join(k for k in rep['ntp'] if k in NTP) + ')'
    elif s.get('ok'):
        refs = [rep['https'][k] for k in ('apple', 'google') if rep['https'][k].get('ok')]
        if refs:   # site − reference, each reference only known to its own bound
            lo, hi = max(s['lo'] - r['hi'] for r in refs), min(s['hi'] - r['lo'] for r in refs)
            ref = 'HTTPS Date of ' + ', '.join(k for k in ('apple', 'google') if rep['https'][k].get('ok'))
        else:
            lo = hi = None; ref = 'none'
    else:
        lo = hi = None; ref = 'none'
    if lo is None:
        verdict = 'unclear'
    elif -LIMIT <= lo and hi <= LIMIT:
        verdict = 'ok'
    elif hi < -LIMIT or lo > LIMIT:
        verdict = 'off'
    else:
        verdict = 'unclear'
    rep['alzijapp_minus_true'] = {'lo': lo if lo is None else round(lo, 3), 'hi': hi if hi is None else round(hi, 3), 'reference': ref}
    rep['verdict'] = verdict
    # Apple and Google as checked against NTP too, so the log shows the references agree with each other
    if offs:
        m = statistics.median(offs)
        rep['others_minus_true'] = {k: [round(v['lo'] - m, 3), round(v['hi'] - m, 3)] for k, v in rep['https'].items() if k != 'alzijapp.com' and v.get('ok')}
    json.dump(rep, open(out_json, 'w'), indent=1)
    f = lambda x: '' if x is None else '%.3f' % x
    open(out_csv, 'w').write(','.join([rep['utc'], verdict, f(lo), f(hi), ref.replace(',', ';'),
                                       str(s.get('rtt_min', '')), str(s.get('samples', ''))]) + '\n')
    print(json.dumps(rep, indent=1))
    sys.exit(1 if verdict == 'off' else 0)


if __name__ == '__main__':
    main()
