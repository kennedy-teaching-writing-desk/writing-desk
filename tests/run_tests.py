#!/usr/bin/env python3
"""Run the Writing Desk test suites against the files in this repository.

Usage:  python3 tests/run_tests.py            (all suites)
        python3 tests/run_tests.py ribbon fonts   (only the named suites)

Needs Python 3 and Playwright with Chromium:
        pip install playwright && python3 -m playwright install chromium
Results and downloaded PDFs go to tests/out/ (safe to delete).
"""
import os,sys,subprocess,time,re,glob,functools,threading,http.server,socketserver
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));ROOT=os.path.dirname(HERE)
OUT=os.path.join(HERE,'out');os.makedirs(OUT,exist_ok=True)
SAMPLE=open(os.path.join(HERE,'fixtures','sample-config.json'),encoding='utf-8').read()
def serve(port,root,sample=False):
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self,*a):pass
        def do_GET(self):
            # port 8791 serves the page with a fixed sample class (fixtures/sample-config.json)
            if sample and self.path.split('?')[0] in ('/','/index.html'):
                h=open(os.path.join(root,'index.html'),encoding='utf-8').read()
                h=re.sub(r'(<script type="application/json" id="desk-config">).*?(</script>)',lambda m:m.group(1)+SAMPLE+m.group(2),h,count=1,flags=re.S)
                b=h.encode();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.end_headers();self.wfile.write(b);return
            return super().do_GET()
    h=functools.partial(Q,directory=root)
    class S(socketserver.ThreadingMixIn,http.server.HTTPServer):allow_reuse_address=True;daemon_threads=True
    s=S(('127.0.0.1',port),h);threading.Thread(target=s.serve_forever,daemon=True).start();return s
servers=[serve(8790,ROOT),serve(8791,ROOT,True),serve(8792,os.path.join(HERE,'fixtures'))]
suites=sorted(os.path.basename(f)[:-3] for f in glob.glob(os.path.join(HERE,'*.py')) if not os.path.basename(f).startswith(('run_','lib_')))
want=sys.argv[1:] or suites
BAD=[r'Traceback',r'\(bad if True\): True',r"^ERR \[.+\]",r'\(bad if any\): (True|.*True)']
env=dict(os.environ,WD_OUT=OUT,WD_ROOT=ROOT,WD_TESTS=HERE)
fails=0
for name in want:
    t=time.time()
    try:
        r=subprocess.run([sys.executable,os.path.join(HERE,name+'.py')],capture_output=True,text=True,timeout=400,env=env,cwd=OUT)
        out=r.stdout+r.stderr;code=r.returncode
    except subprocess.TimeoutExpired:
        out='timed out';code=1
    open(os.path.join(OUT,name+'.log'),'w').write(out)
    def bad(l):
        if not any(re.search(b,l) for b in BAD):return False
        # console noise from the mock GitHub server's deliberate 401/404 answers is expected
        if l.startswith('ERR [') and all('Failed to load resource' in x for x in re.findall(r"'([^']*)'",l)):return False
        return True
    hit=[l for l in out.splitlines() if bad(l)]
    ok=code==0 and not hit
    fails+=0 if ok else 1
    print(f"{'PASS' if ok else 'FAIL'}  {name:<24} {time.time()-t:5.0f}s"+('' if ok else '   '+(hit[0] if hit else 'exit code %d'%code)[:110]))
print(f"\n{len(want)-fails} of {len(want)} suites passed. Full output for each suite is in tests/out/<name>.log.")
sys.exit(1 if fails else 0)
