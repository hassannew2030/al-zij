# Compares the two builds (site-cur = main, site-prop = main + _config.yml) and scans what stays published.
import os, re, json, subprocess, collections

def files(root):
    out = {}
    for dp, dn, fn in os.walk(root):
        for f in fn:
            p = os.path.join(dp, f)
            out[os.path.relpath(p, root)] = os.path.getsize(p)
    return out

cur, prop = files('site-cur'), files('site-prop')
os.makedirs('report', exist_ok=True)

def dump(name, d):
    with open('report/' + name, 'w', encoding='utf-8') as f:
        f.write(''.join('%s\t%s\n' % (k, v) for k, v in sorted(d.items())))

dump('files-cur.txt', cur)
dump('files-prop.txt', prop)

def top(rel):
    return rel.split('/')[0] if '/' in rel else '(root)'

removed = sorted(set(cur) - set(prop))
added = sorted(set(prop) - set(cur))
changed = sorted(k for k in set(cur) & set(prop) if cur[k] != prop[k])
cc = collections.Counter(top(k) for k in cur)
pc = collections.Counter(top(k) for k in prop)
S = []
S.append('cur: %d files, %d bytes | prop: %d files, %d bytes' % (len(cur), sum(cur.values()), len(prop), sum(prop.values())))
S.append('per top folder cur/prop: ' + ', '.join('%s:%d/%d' % (k, cc[k], pc.get(k, 0)) for k in sorted(cc)))
S.append('removed by top folder: ' + json.dumps(collections.Counter(top(k) for k in removed), ensure_ascii=False))
S.append('added in prop: %d %s' % (len(added), added[:20]))
S.append('in both but different size: %d %s' % (len(changed), changed[:30]))
with open('report/removed.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(removed) + '\n')

EXCL = ('docs/', 'tools/', 'tests/', 'design/')
tracked = subprocess.run(['git', '-C', 'prop', 'ls-files', '-z'], capture_output=True).stdout.decode('utf-8').split('\0')
missing = []
for t in tracked:
    if not t or t.startswith(EXCL):
        continue
    parts = t.split('/')
    if any(p.startswith('.') or p.startswith('_') for p in parts):
        continue
    if t in prop or (t.endswith('.md') and t[:-3] + '.html' in prop):
        continue
    missing.append(t)
S.append('tracked files outside the excluded folders that prop does NOT publish: %d %s' % (len(missing), missing[:60]))
left = [k for k in prop if k.startswith(EXCL)]
S.append('files of the excluded folders still in prop: %d %s' % (len(left), left[:20]))
gone_needed = [k for k in removed if not k.startswith(EXCL)]
S.append('removed files outside the excluded folders: %d %s' % (len(gone_needed), gone_needed[:60]))

TEXT = {'.html', '.htm', '.js', '.mjs', '.json', '.txt', '.xml', '.css', '.md', '.py', '.yml', '.yaml', '.svg', '.webmanifest', '.sh', ''}
P = {
    'NAME': re.compile(r'(?<![؀-ۿ])حسن(?![؀-ۿ])|Hassan|HASSAN|TMAISH|Tmaish|طميش|Tumaysh'),
    'MODEL': re.compile(r'claude|anthropic|\bopus\b|fable|mythos|\bsonnet\b|\bhaiku\b', re.I),
    'DISTRICT': re.compile(r'السنابل|sanabel', re.I),
    'ACCOUNT': re.compile(r'orlando', re.I),
    'PHONE': re.compile(r'(?<![\d.])(?:\+?966|00966)5\d{8}(?!\d)|(?<![\d.])05\d{8}(?!\d)'),
}
EMAIL = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
hits = collections.defaultdict(list)
emails, efirst = collections.Counter(), {}
for rel in sorted(prop):
    if os.path.splitext(rel)[1].lower() not in TEXT:
        continue
    try:
        s = open(os.path.join('site-prop', rel), encoding='utf-8').read()
    except Exception:
        continue
    for i, line in enumerate(s.split('\n'), 1):
        for k, p in P.items():
            for m in p.finditer(line):
                a, b = max(0, m.start() - 90), min(len(line), m.end() + 90)
                hits[k].append('%s:%d: ...%s...' % (rel, i, line[a:b]))
        for m in EMAIL.finditer(line):
            e = m.group(0)
            emails[e] += 1
            efirst.setdefault(e, '%s:%d' % (rel, i))
for k in P:
    with open('report/hits-%s.txt' % k, 'w', encoding='utf-8') as f:
        f.write('\n'.join(hits[k]) + '\n')
    S.append('%s: %d hits' % (k, len(hits[k])))
with open('report/emails.txt', 'w', encoding='utf-8') as f:
    f.write(''.join('%s\t%d\t%s\n' % (e, n, efirst[e]) for e, n in emails.most_common()))
S.append('distinct emails: %d' % len(emails))
with open('report/summary.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(S) + '\n')
print('\n'.join(S))
