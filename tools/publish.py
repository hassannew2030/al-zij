#!/usr/bin/env python3
"""Publish pending branches to main in one go, and stop at the first error.

    python3 tools/publish.py --desc "what this publish does" pending/a pending/b [--trailer "..."] [--dry-run]

What it does, in order (any failure stops everything; nothing is pushed unless every step passed):
  1. fetch; work in a fresh temporary worktree on top of origin/main (your own checkout is never touched)
  2. beta backup of the live build (tools/make_beta.py) and commit of the WHOLE beta folder
  3. merge each pending branch with --no-ff (a conflict stops the publish)
  4. new build number: window.ZIJ_BUILD in index.html, version.json, and ?v= of every page script
     that changed in this publish
  5. checks: node --check on changed .js files, every <script type="application/json"> block parses,
     version.json parses, each merged branch is inside the result
  6. push to main (skipped with --dry-run), then wait for the GitHub Pages run of that exact commit
     and report its result
Only branches named pending/... are accepted.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time

ap = argparse.ArgumentParser()
ap.add_argument('branches', nargs='+')
ap.add_argument('--desc', required=True)
ap.add_argument('--trailer', default='')
ap.add_argument('--dry-run', action='store_true')
ap.add_argument('--repo', default='.')
ap.add_argument('--gh-repo', default='hassannew2030/al-zij')
A = ap.parse_args()

def run(cmd, cwd, capture=True):
    r = subprocess.run(cmd, cwd=cwd, capture_output=capture, text=True)
    if r.returncode != 0:
        raise SystemExit('STOP: ' + ' '.join(cmd) + '\n' + (r.stdout or '') + (r.stderr or ''))
    return (r.stdout or '').strip()

def msg(title):
    return title + ('\n\n' + A.trailer if A.trailer else '')

repo = os.path.abspath(A.repo)
for b in A.branches:
    if not b.startswith('pending/'):
        raise SystemExit('STOP: only pending/... branches can be published: ' + b)
run(['git', 'fetch', '-q', 'origin'], repo)
for b in A.branches:
    run(['git', 'rev-parse', '--verify', 'origin/' + b], repo)
base = run(['git', 'rev-parse', 'origin/main'], repo)

tmp = tempfile.mkdtemp(prefix='zij-publish-')
wt = os.path.join(tmp, 'wt')
run(['git', 'worktree', 'add', '-q', '--detach', wt, base], repo)
try:
    # 2. beta backup = the live build, before this publish
    run([sys.executable, 'tools/make_beta.py'], wt)
    run(['git', 'add', 'beta/'], wt)
    if run(['git', 'status', '--porcelain', '--', 'beta/'], wt):
        run(['git', 'commit', '-q', '-m', msg('Beta backup = the live build, before: ' + A.desc)], wt)

    # 3. merges
    for b in A.branches:
        run(['git', 'merge', '--no-ff', '-q', 'origin/' + b, '-m', msg('Merge ' + b)], wt)

    # 4. build number
    B = str(int(time.time()))
    changed = run(['git', 'diff', '--name-only', base, 'HEAD'], wt).splitlines()
    p = os.path.join(wt, 'index.html')
    s = open(p, encoding='utf-8').read()
    s, n = re.subn(r'window\.ZIJ_BUILD="\d+"', 'window.ZIJ_BUILD="%s"' % B, s, count=1)
    if n != 1:
        raise SystemExit('STOP: window.ZIJ_BUILD not found exactly once in index.html')
    bumped = []
    for js in sorted(set(re.findall(r'<script src="([\w./-]+\.js)\?v=\d+"', s))):
        if js in changed:
            s, k = re.subn(r'(<script src="%s\?v=)\d+"' % re.escape(js), r'\g<1>%s"' % B, s)
            if k:
                bumped.append(js)
    open(p, 'w', encoding='utf-8').write(s)
    vp = os.path.join(wt, 'version.json')
    v, n = re.subn(r'\d{10}', B, open(vp).read(), count=1)
    if n != 1:
        raise SystemExit('STOP: no build number in version.json')
    open(vp, 'w').write(v)

    # 5. checks
    json.load(open(vp))
    blocks = re.findall(r'<script type="application/json"[^>]*>(.*?)</script>', s, flags=re.S)
    for i, blk in enumerate(blocks):
        try:
            json.loads(blk)
        except Exception as e:
            raise SystemExit('STOP: JSON block %d in index.html does not parse: %s' % (i, e))
    for f in changed:
        if f.endswith('.js') and os.path.exists(os.path.join(wt, f)) and shutil.which('node'):
            run(['node', '--check', f], wt)
    run(['git', 'commit', '-q', '-m', msg('Publish build %s: %s' % (B, A.desc)), '--', 'index.html', 'version.json'], wt)
    for b in A.branches:
        run(['git', 'merge-base', '--is-ancestor', 'origin/' + b, 'HEAD'], wt)
    head = run(['git', 'rev-parse', 'HEAD'], wt)
    print('build', B, '| merged:', ', '.join(A.branches), '| ?v= bumped:', ', '.join(bumped) or 'none',
          '| JSON blocks:', len(blocks), '| changed files:', len(changed))
    print(run(['git', 'log', '--oneline', base + '..HEAD'], wt))

    # 6. push and the Pages run
    if A.dry_run:
        print('DRY RUN: nothing pushed')
    else:
        run(['git', 'push', '-q', 'origin', 'HEAD:refs/heads/main'], wt)
        print('pushed', head[:7], 'to main')
        result = None
        for _ in range(60):
            time.sleep(15)
            out = run(['gh', 'run', 'list', '-R', A.gh_repo, '-L', '10', '--json', 'name,headSha,status,conclusion'], repo)
            for r in json.loads(out):
                if r['name'] == 'pages build and deployment' and r['headSha'] == head and r['status'] == 'completed':
                    result = r['conclusion']
            if result:
                break
        print('Pages run for', head[:7] + ':', result or 'not finished after 15 minutes')
        if result != 'success':
            sys.exit(1)
finally:
    subprocess.run(['git', 'worktree', 'remove', '--force', wt], cwd=repo, capture_output=True)
    shutil.rmtree(tmp, ignore_errors=True)
