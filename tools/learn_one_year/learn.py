"""Experiment (5 Dec 2026): can the sky equation learn a country's rule from ONE year of its official table,
then write the next years by itself?  Research only: nothing here is used by the app.

The learner knows astronomy (where the sun is) and a generic family of prayer-time rules used around the world.
It does NOT know Umm al-Qura's rule. From a training table it chooses, by best fit:
  - Fajr: a depression angle (14°..21°)
  - Sunrise / Maghrib: the altitude of the sun's upper limb (-0.5°..-1.2°)
  - Asr: shadow factor 1 or 2
  - Isha: an angle, or a fixed number of minutes after Maghrib per Hijri month
  - for every prayer: when the sun is sampled (at the event itself, or at a fixed hour) and a constant offset
    in seconds before the minute is rounded up (this covers ceil / round / floor and any 'safety minutes')
  - 'delay days' (days printed with the previous day's sun): detected in the table; a periodic rule is kept only
    if it also predicts the second half of the training year from the first half
  - ΔT: kept at 69 s unless a scan helps in the same half-year test
Usage: python3 learn.py  (writes results/*.json and prints the tables)
"""
import json, os, sys, math, datetime, itertools
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'uq_formula'))
from vsop import sun_vsop  # VSOP87 sun: (dec rad, EoT min) for JD (UT)

R = np.pi / 180; TZ = 3.0
PR = ['fajr', 'sunrise', 'dhuhr', 'asr', 'maghrib', 'isha']
JEDDAH_TXT = '/home/claude/al-zij/tests/prayer/uq-jeddah-official'


# ---------------- data ----------------
def tomin(s): return int(s[:2]) * 60 + int(s[3:5])


def load_years(years):
    idx = json.load(open(os.path.join(ROOT, 'data/uq/index.json')))
    C = idx['cities']; ids = [str(c[0]) for c in C]
    lat = np.array([c[1] for c in C]); lon = np.array([c[2] for c in C]); names = [c[4] for c in C]
    out = {}
    for y in years:
        d = json.load(open(os.path.join(ROOT, f'data/uq/{y}.json')))
        n = len(d['hijri'])
        obs = np.array([[[tomin(t) for t in d['cities'][i][k].split()] for k in range(n)] for i in ids])
        dates = [datetime.date(y, 1, 1) + datetime.timedelta(days=k) for k in range(n)]
        hm = np.array([int(h.split('-')[1]) for h in d['hijri']])
        out[y] = dict(obs=obs, dates=dates, hmonth=hm)
    return ids, lat, lon, names, out


def load_jeddah(y):
    rows = [l.split() for l in open(f'{JEDDAH_TXT}/jeddah-{y}.txt') if l.strip()]
    dates = [datetime.date.fromisoformat(r[0]) for r in rows]
    obs = np.array([[tomin(t) for t in r[1:7]] for r in rows])[None]
    hm = np.array([int(r[7].split('-')[1]) for r in rows])
    return dict(obs=obs, dates=dates, hmonth=hm)


# ---------------- sun, precomputed per day on a 10-minute grid (the sun does not depend on the city) ----------------
GRID = np.arange(0, 1441, 10.0)


def jd0(dates):
    return np.array([d.toordinal() + 1721424.5 for d in dates])  # JD at 00:00 UT


class Sun:
    def __init__(self, dates, dt=69.0):
        self.J = jd0(dates)
        jd = self.J[:, None] + (GRID[None, :] / 60 - TZ) / 24
        dec, eot = sun_vsop(jd.ravel(), dt)
        self.dec = dec.reshape(jd.shape); self.eot = eot.reshape(jd.shape)

    def at(self, t, rows=None):
        """t: (NC,ND) local minutes -> dec, eot by linear interpolation on each day's grid"""
        t = np.clip(t, 0, 1440 - 1e-9); i = (t // 10).astype(int); f = (t - i * 10) / 10
        dd = self.dec if rows is None else self.dec[rows]; ee = self.eot if rows is None else self.eot[rows]
        D = np.arange(dd.shape[0])[None, :]
        return dd[D, i] * (1 - f) + dd[D, i + 1] * f, ee[D, i] * (1 - f) + ee[D, i + 1] * f


def ha(alt, lat, dec):
    c = (np.sin(alt * R) - np.sin(lat * R) * np.sin(dec)) / (np.cos(lat * R) * np.cos(dec))
    with np.errstate(invalid='ignore'):
        return np.arccos(c) / R * 4


SAMPLING = ['event', 'dec24_eot12', 'dec12_eot12', 'dec0_eot12']


def raw_event(S, lat, lon, kind, param, sampling, shift=None):
    """unrounded local minute (NC,ND). kind: 'angle' (param = depression°, morning), 'rise' / 'set' (param = altitude°),
    'transit', 'asr' (param = shadow factor). shift: bool (ND,) -> use the previous day's sun."""
    NC = lat.shape[0]; ND = S.dec.shape[0]
    rows = np.arange(ND)
    if shift is not None and shift.any():
        rows = rows - shift.astype(int); rows = np.maximum(rows, 0)
    lat = lat[:, None]; lon = lon[:, None]
    base = 720 + 60 * TZ - 4 * lon
    sign = {'angle': -1, 'rise': -1, 'set': 1, 'transit': 0, 'asr': 1, 'isha_angle': 1}[kind]
    def alt_of(dec):
        if kind in ('angle', 'isha_angle'): return -param
        if kind in ('rise', 'set'): return param
        if kind == 'asr': return np.arctan(1 / (param + np.abs(np.tan(lat * R - dec)))) / R
        return 0
    if sampling == 'event':
        t = np.full((NC, ND), 720.0 + sign * 360)
        for _ in range(4):
            dec, e = S.at(t, rows); t = base - e + (sign * ha(alt_of(dec), lat, dec) if sign else 0)
        return t
    h = {'dec24_eot12': 1440, 'dec12_eot12': 720, 'dec0_eot12': 0}[sampling]
    dec, _ = S.at(np.full((NC, ND), float(h)), rows); _, e = S.at(np.full((NC, ND), 720.0), rows)
    return base - e + (sign * ha(alt_of(dec), lat, dec) if sign else 0)


OFFS = np.arange(-120, 120.5, 0.5) / 60  # seconds -> minutes


def best_offset(t, obs, mask=None):
    """constant c (min) maximising ceil(t+c)==obs; returns (c, matches)"""
    tt = t.ravel(); oo = obs.ravel()
    if mask is not None: m = mask.ravel(); tt = tt[m]; oo = oo[m]
    ok = ~np.isnan(tt); tt = tt[ok]; oo = oo[ok]
    best = (0.0, -1)
    for c in OFFS:
        n = int((np.ceil(tt + c - 1e-9) == oo).sum())
        if n > best[1]: best = (float(c), n)
    return best


def rnd(t, c): return np.ceil(t + c - 1e-9)


# ---------------- the learner ----------------
def fit_rule(S, lat, lon, obs, hmonth, shift=None, mask_days=None):
    """choose every element of the rule by best fit on this table"""
    NC, ND, _ = obs.shape
    M = None if mask_days is None else np.broadcast_to(mask_days[None, :], (NC, ND))
    rule = {}
    cand = {
        'fajr': [('angle', a / 100, s) for a in range(1400, 2101, 25) for s in SAMPLING],
        'sunrise': [('rise', -a / 1000, s) for a in range(500, 1201, 25) for s in ['event', 'dec24_eot12', 'dec12_eot12']],
        'dhuhr': [('transit', 0, s) for s in ['event', 'dec12_eot12']],
        'asr': [('asr', k, s) for k in (1, 2) for s in SAMPLING],
        'maghrib': [('set', -a / 1000, s) for a in range(500, 1201, 25) for s in ['event', 'dec24_eot12', 'dec12_eot12']],
    }
    for k, cl in cand.items():
        p = PR.index(k); best = None
        for kind, prm, smp in cl:
            t = raw_event(S, lat, lon, kind, prm, smp, shift)
            c, n = best_offset(t, obs[:, :, p], M)
            if best is None or n > best[0]: best = (n, kind, prm, smp, c)
        # refine angle / altitude finely around the best
        n, kind, prm, smp, c = best
        if kind in ('angle', 'rise', 'set'):
            step = 0.25 if kind == 'angle' else 0.025
            for q in np.arange(prm - step, prm + step + 1e-9, step / 10):
                t = raw_event(S, lat, lon, kind, q, smp, shift); c2, n2 = best_offset(t, obs[:, :, p], M)
                if n2 > n: n, prm, c = n2, float(q), c2
        rule[k] = dict(kind=kind, param=round(float(prm), 4), sampling=smp, offset_s=round(c * 60, 1))
    # Isha: angle, or fixed minutes after Maghrib per Hijri month
    d = obs[:, :, 5] - obs[:, :, 4]
    if M is not None: dd = np.where(M, d, -999)
    else: dd = d
    const_per_day = all(len(set(dd[:, j][dd[:, j] != -999])) <= 1 for j in range(ND))
    if const_per_day:
        bym = {}
        for j in range(ND):
            v = dd[:, j][dd[:, j] != -999]
            if len(v): bym.setdefault(int(hmonth[j]), []).append(int(v[0]))
        mm = {m: max(set(v), key=v.count) for m, v in bym.items()}
        default = max(set(mm.values()), key=list(mm.values()).count)
        rule['isha'] = dict(kind='after_maghrib', minutes_by_hijri_month={m: v for m, v in mm.items() if v != default}, default=default)
    else:
        best = None
        for a in np.arange(14, 21.01, 0.25):
            for s in SAMPLING:
                t = raw_event(S, lat, lon, 'isha_angle', a, s, shift); c, n = best_offset(t, obs[:, :, 5], M)
                if best is None or n > best[0]: best = (n, a, s, c)
        rule['isha'] = dict(kind='angle', param=float(best[1]), sampling=best[2], offset_s=round(best[3] * 60, 1))
    return rule


def apply_rule(S, lat, lon, rule, hmonth, shift=None):
    NC = lat.shape[0]; ND = S.dec.shape[0]; out = np.zeros((NC, ND, 6))
    for k in ['fajr', 'sunrise', 'dhuhr', 'asr', 'maghrib']:
        r = rule[k]; t = raw_event(S, lat, lon, r['kind'], r['param'], r['sampling'], shift)
        out[:, :, PR.index(k)] = rnd(t, r['offset_s'] / 60)
    r = rule['isha']
    if r['kind'] == 'after_maghrib':
        add = np.array([r['minutes_by_hijri_month'].get(int(m), r['default']) for m in hmonth])
        out[:, :, 5] = out[:, :, 4] + add[None, :]
    else:
        out[:, :, 5] = rnd(raw_event(S, lat, lon, 'isha_angle', r['param'], r['sampling'], shift), r['offset_s'] / 60)
    return out


def detect_delays(S, lat, lon, rule, obs, hmonth):
    """days the table prints with the previous day's sun: more matches when the sun is taken one day early"""
    a = apply_rule(S, lat, lon, rule, hmonth)
    b = apply_rule(S, lat, lon, rule, hmonth, shift=np.ones(S.dec.shape[0], bool))
    ma = (a[:, :, :5] == obs[:, :, :5]).sum(axis=(0, 2)); mb = (b[:, :, :5] == obs[:, :, :5]).sum(axis=(0, 2))
    n = obs.shape[0] * 5
    return (mb - ma) > max(2, 0.01 * n)   # clearly better, not a tie


def fit_periodic(dates, flags):
    """delay days as a periodic window: day n is a delay day if (n - phase) mod P < W. Best P, phase, W on the flags."""
    n = np.array([(d - datetime.date(2000, 1, 1)).days for d in dates], float)
    best = None
    for P in np.arange(25.0, 35.0, 0.01):
        for W in (0.5, 1.0, 1.5, 2.0):
            ph = (n % P)
            for p0 in np.arange(0, P, 0.25):
                pred = ((ph - p0) % P) < W
                s = int((pred == flags).sum())
                if best is None or s > best[0]: best = (s, P, p0, W)
    return dict(P=round(best[1], 3), phase=round(best[2], 3), W=best[3])


def periodic_flags(dates, pr):
    n = np.array([(d - datetime.date(2000, 1, 1)).days for d in dates], float)
    return (((n % pr['P']) - pr['phase']) % pr['P']) < pr['W']


def score(pred, obs):
    eq = pred == obs
    return dict(times=float(eq.mean() * 100), days=float(eq.all(axis=2).mean() * 100),
                diff=int((~eq).sum()), max_diff=int(np.abs(pred - obs).max()), n=int(eq.size))


# ---------------- the current full equation (as on alzijapp.com: UQSky) ----------------
def ieee_lag(dates):
    out = []
    for d in dates:
        x = (d - datetime.date(2000, 1, 1)).days - 0.625
        out.append((x / 36525) * 36525 < x)
    return np.array(out)


def full_equation(S, lat, lon, dates, hmonth):
    rule = {'fajr': dict(kind='angle', param=18.5, sampling='dec24_eot12', offset_s=1.0),
            'sunrise': dict(kind='rise', param=-0.8333, sampling='event', offset_s=2.0 - 60),  # floor = ceil - 1 min
            'dhuhr': dict(kind='transit', param=0, sampling='event', offset_s=1.0),
            'asr': dict(kind='asr', param=1, sampling='dec24_eot12', offset_s=1.0),
            'maghrib': dict(kind='set', param=-0.8333, sampling='event', offset_s=1.0),
            'isha': dict(kind='after_maghrib', minutes_by_hijri_month={9: 120}, default=90)}
    return apply_rule(S, lat, lon, rule, hmonth, shift=ieee_lag(dates))
