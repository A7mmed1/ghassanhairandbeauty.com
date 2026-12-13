#!/usr/bin/python3
"""Installed as a root-owned file. Run only as ghassan-deploy."""
import fcntl, os, pwd, re, shutil, subprocess as sp, sys, tempfile, time
from pathlib import Path
assert pwd.getpwuid(os.getuid()).pw_name == 'ghassan-deploy'
home = Path('/var/lib/ghassan-deploy')
web = Path('/var/www/ghassan')
releases = web/'releases'
current = web/'current'
lock = (home/'lock').open('a')
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
os.umask(0o022)
def git(*args):
    return sp.check_output(['git','-C',str(home/'repo.git'),*args])
def switch(target):
    tmp = web/'current.next'
    tmp.unlink(missing_ok=True)
    tmp.symlink_to(target)
    tmp.replace(current)
def health():
    host = 'ghassanhairandbeauty.com'
    for page in ['', 'contact.html','gallery.html','home.html','services.html','pricing.html']:
        body = sp.check_output(['curl','-fsS','--max-time','6','--noproxy','*','--resolve',host+':443:127.0.0.1','https://'+host+'/'+page])
        if not body or (page and body != (current/page).read_bytes()) or (not page and b'ghassan' not in body.lower()):
            raise RuntimeError('Origin check failed /'+page)
mode = sys.argv[1:] 
if mode == ['check']:
    health()
    print('Six origin checks passed')
    sys.exit()
if mode not in ([], ['prepare']):
    sys.exit('Invalid mode')
git('fetch','--quiet','--no-tags','origin','refs/heads/main:refs/remotes/origin/main')
rev = git('rev-parse','refs/remotes/origin/main').decode().strip()
target = releases/rev
prior = current.resolve() if current.is_symlink() else None
if prior == target:
    sys.exit()
if (home/'hold').exists():
    sys.exit('Deployment paused. Inspect hold file.')
if not prior and not mode:
    sys.exit('Initial prepare required')
if prior and mode:
    sys.exit('Already initialized')
if prior:
    git('merge-base','--is-ancestor',prior.name,rev)
    health()
if target.exists():
    sys.exit('Release already exists. Inspect before retrying.')
stage = Path(tempfile.mkdtemp(dir=releases,prefix='.stage-'))
try:
    for entry in git('ls-tree','-rz',rev,'site/').split(b'\0'):
        if not entry: continue
        header, name = entry.split(b'\t',1)
        path = Path(os.fsdecode(name))
        if not header.startswith(b'100644 blob ') or path.parts[0]!='site' or any(p.startswith('.') for p in path.parts):
            raise ValueError('Unexpected site entry')
        if path.suffix.lower() not in '.html .php .css .js .jpg .jpeg .png .gif .ico .eot .ttf .woff .woff2 .svg .webp .shtml .avif .txt .xml .pdf'.split():
            raise ValueError('Unexpected extension '+path.suffix)
    archive = git('archive',rev+':site')
    sp.run(['tar','-xf','-','--no-same-owner','--no-same-permissions','-C',str(stage)],input=archive,check=True)
    for page in 'index.php home.html pricing.html gallery.html services.html contact.html contact.php js/contact.js'.split():
        if not (stage/page).stat().st_size: raise ValueError(page)
    for f in stage.rglob('*'):
        if f.is_file():
            if re.search(rb'AIza[A-Za-z0-9_-]{35}|BEGIN (OPENSSH |RSA |EC )?PRIVATE KEY',f.read_bytes()):
                raise ValueError('Unexpected key material')
            if f.suffix.lower()=='.php':
                sp.run(['php','-l',str(f)],check=True)
    contact = stage/'contact.html'
    page = contact.read_bytes()
    key = (home/'maps').read_bytes().strip()
    if not re.fullmatch(rb'AIza[A-Za-z0-9_-]{35}',key) or page.count(b'__GHASSAN_MAPS_KEY__')!=1 or b'contact.php' not in page:
        raise ValueError('Invalid contact template or Maps setting')
    contact.write_bytes(page.replace(b'__GHASSAN_MAPS_KEY__',key))
    stage.chmod(0o755)
    stage.rename(target)
finally:
    if stage.exists(): shutil.rmtree(stage)
if mode:
    switch(target)
    print('Prepared', rev)
    sys.exit()
(home/'hold').write_text('Pending health check '+rev+' prior '+prior.name)
switch(target)
try:
    time.sleep(3)
    health()
except BaseException:
    switch(prior)
    print('Restored',prior.name)
    raise
(home/'hold').unlink()
print('Activated',rev)
others=sorted([p for p in releases.iterdir() if re.fullmatch('[a-f0-9]{40}',p.name) and p!=target],key=lambda p:p.stat().st_mtime,reverse=True)
for old in others[4:]:
    shutil.rmtree(old)
