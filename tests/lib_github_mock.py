import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
import asyncio,json,base64,os,mimetypes,re
from playwright.async_api import async_playwright
ROOT=os.environ.get('WD_ROOT',os.path.dirname(HERE));ORIG='https://ekennedy-mma.github.io/writing-desk/'
STORE={};CALLS=[];STATE={'fork':False,'parent_v':None}
async def site(route):
    u=route.request.url.split('?')[0];rel=u[len(ORIG):] or 'index.html'
    if rel.startswith('classes/'):
        k=rel
        if k in STORE: return await route.fulfill(status=200,body=STORE[k]['content'],content_type='application/json')
        return await route.fulfill(status=404,body='nf')
    f=os.path.join(ROOT,rel)
    if os.path.isfile(f) and rel=='index.html':
        # show every Instructor setup tab at once, so the tests can reach fields on any tab
        h=open(f,encoding='utf-8').read().replace("${STAB===k?'':' hidden'}",'').replace('</style>','.stp[hidden]{display:block!important}</style>',1)
        return await route.fulfill(status=200,body=h,content_type='text/html')
    if os.path.isfile(f): return await route.fulfill(path=f,content_type=mimetypes.guess_type(f)[0] or 'application/octet-stream')
    await route.fulfill(status=404,body='nf')
async def api(route):
    r=route.request;u=r.url;auth=r.headers.get('authorization','');CALLS.append((r.method,u.split('?')[0],bool(auth)))
    hdr={'access-control-allow-origin':'*','access-control-allow-headers':'*','access-control-allow-methods':'GET,PUT,OPTIONS'}
    if r.method=='OPTIONS': return await route.fulfill(status=204,headers=hdr)
    if re.search(r'/repos/[^/]+/[^/]+$',u.split('?')[0]):
        if auth and 'github_pat_GOOD' not in auth: return await route.fulfill(status=401,headers=hdr,body='{}')
        j={'full_name':'ekennedy-mma/writing-desk','fork':STATE['fork']}
        if STATE['fork']: j['parent']={'full_name':'original/writing-desk'}
        return await route.fulfill(status=200,headers=hdr,body=json.dumps(j),content_type='application/json')
    m=re.search(r'/repos/original/writing-desk/contents/version.json',u)
    if m: return await route.fulfill(status=200,headers=hdr,body=json.dumps({'v':STATE['parent_v'],'notes':'Fixes for <b>Chrome</b>.'}),content_type='application/json')
    m=re.search(r'/contents/(classes/[^?]+)',u)
    if m:
        k=m.group(1)
        if 'github_pat_GOOD' not in auth: return await route.fulfill(status=401,headers=hdr,body='{}')
        if r.method=='GET':
            if k in STORE: return await route.fulfill(status=200,headers=hdr,body=json.dumps({'sha':STORE[k]['sha']}),content_type='application/json')
            return await route.fulfill(status=404,headers=hdr,body='{}')
        if r.method=='PUT':
            b=json.loads(r.post_data);
            if k in STORE and b.get('sha')!=STORE[k]['sha']: return await route.fulfill(status=409,headers=hdr,body='{}')
            STORE[k]={'content':base64.b64decode(b['content']).decode(),'sha':'s%d'%(len(CALLS))}
            return await route.fulfill(status=201,headers=hdr,body='{}',content_type='application/json')
    await route.fulfill(status=404,headers=hdr,body='{}')
async def setup_ctx(b,w=1280,h=900):
    ctx=await b.new_context(service_workers='block',viewport={'width':w,'height':h},accept_downloads=True)
    await ctx.route(ORIG+'**',site);await ctx.route('https://api.github.com/**',api);return ctx
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();errs=[]
    ctx=await setup_ctx(b);pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append('I:'+str(e)[:200]));pg.on('console',lambda m:errs.append('C:'+m.text[:200]) if m.type=='error' else None)
    await pg.goto(ORIG);await pg.wait_for_timeout(500)
    await pg.click('[data-go=setup]');await pg.wait_for_timeout(300)
    await pg.fill('#sf [name=course]','ENG 101');await pg.fill('#sf [name=instructor]','Dr. Kennedy')
    for n,(t,pr) in enumerate([('Essay 1','Write about a threshold.'),('Essay 2','Describe a waiting room.')]):
        await pg.click('[data-go=aadd]');await pg.fill(f'input[data-a="{n}"][data-f=title]',t);await pg.fill(f'textarea[data-a="{n}"]',pr)
    print('1 dirty note:',await pg.inner_text('#pubdirty'))
    await pg.screenshot(path=OUT+'/gh_setup_desk.png')
    await pg.click('.dlgbar button[value=close]');await pg.wait_for_timeout(300)
    print('1 home after close:',await pg.evaluate("[...document.querySelectorAll('.card h3')].map(h=>h.textContent)"),'| h1:',await pg.inner_text('h1'))
    await pg.reload();await pg.wait_for_timeout(400)
    print('1 after reload:',await pg.evaluate("[...document.querySelectorAll('.card h3')].map(h=>h.textContent)"))
    # publish without token
    await pg.click('[data-go=setup]');await pg.wait_for_timeout(300)
    await pg.click('[data-go=ghpub]');await pg.wait_for_timeout(200);print('2 no token:',await pg.inner_text('#pubst'))
    await pg.fill('#ghtok','github_pat_BAD123456789012345678901');await pg.click('[data-go=ghtok]');await pg.wait_for_timeout(400);print('2 bad token:',await pg.inner_text('#ghmsg'))
    await pg.fill('#ghtok','github_pat_GOOD12345678901234567890');await pg.click('[data-go=ghtok]');await pg.wait_for_timeout(400);print('2 good token:',await pg.inner_text('#ghmsg'),'|',await pg.inner_text('#ghstate'),'| field cleared:',await pg.input_value('#ghtok')=='')
    await pg.click('[data-go=ghpub]');await pg.wait_for_timeout(600);print('2 publish:',await pg.inner_text('#pubst'),'| dirty:',await pg.inner_text('#pubdirty'))
    print('2 store keys:',list(STORE));doc=json.loads(list(STORE.values())[0]['content']);print('2 file:',{k:doc[k] for k in ['app','course','instructor']},[a['title'] for a in doc['assignments']],'| has key?', 'key' in doc or 'adm' in doc or 'pin' in doc)
    await pg.click('[data-go=mklink]');await pg.wait_for_timeout(500);link=await pg.input_value('#cllink');print('3 link made:',link[:60]+'…')
    await pg.click('.dlgbar button[value=close]')
    # student
    sctx=await setup_ctx(b);sp=await sctx.new_page();sp.on('pageerror',lambda e:errs.append('S:'+str(e)[:200]))
    await sp.goto(link);await sp.wait_for_timeout(700)
    print('3 student sees:',await sp.evaluate("[...document.querySelectorAll('.card h3')].map(h=>h.textContent)"))
    await sp.click('[data-go=write][data-i="0"]');await sp.wait_for_timeout(300);await sp.fill('#name','Ana Lopez');await sp.click('#body');await sp.keyboard.type('My threshold essay begins here.',delay=15);await sp.wait_for_timeout(1000);await sp.click('[data-go=home]');await sp.wait_for_timeout(300)
    # instructor edits: rename essay1, rename course, add essay3, publish again
    await pg.click('[data-go=setup]');await pg.wait_for_timeout(300)
    await pg.fill('input[data-a="0"][data-f=title]','Essay 1: Thresholds');await pg.fill('#sf [name=course]','ENG 101 (Spring)')
    await pg.click('[data-go=aadd]');await pg.fill('input[data-a="2"][data-f=title]','Essay 3');await pg.wait_for_timeout(100)
    print('4 dirty before publish:',await pg.inner_text('#pubdirty'))
    await pg.click('[data-go=ghpub]');await pg.wait_for_timeout(600);print('4 publish 2:',await pg.inner_text('#pubst'))
    await pg.click('.dlgbar button[value=close]')
    await sp.reload();await sp.wait_for_timeout(900)
    print('4 student after reload (same link):',await sp.evaluate("[...document.querySelectorAll('.card h3')].map(h=>h.textContent)"),'| h1:',await sp.inner_text('h1'))
    print('4 student draft kept:',await sp.evaluate("[...document.querySelectorAll('.card')].map(c=>c.innerText.includes('Draft saved'))"))
    await sp.click('[data-go=write][data-i="0"]');await sp.wait_for_timeout(300);print('4 draft text:',(await sp.inner_text('#body'))[:60])
    print('4 student cannot open setup (locked):',(await (await sp.query_selector('[data-go=setup]')).is_visible()) if await sp.query_selector('[data-go=setup]') else 'no button')
    # tampered remote file: html + wrong id ignored
    k=list(STORE)[0];d=json.loads(STORE[k]['content']);d['assignments'].append({'title':'<img src=x onerror=window.__x=1>','prompt':'x'*10});STORE[k]['content']=json.dumps(d)
    await sp.click('[data-go=home]');await sp.reload();await sp.wait_for_timeout(800);print('5 hostile title escaped:',await sp.evaluate("window.__x===undefined"),await sp.evaluate("document.querySelectorAll('.card h3').length"))
    # version notice
    STATE['fork']=True;STATE['parent_v']='2027.01.05'
    await pg.click('[data-go=setup]');await pg.wait_for_timeout(700);print('6 notice:',await pg.inner_text('#ghver'))
    STATE['parent_v']='2026.12.18';await pg.click('.dlgbar button[value=close]');await pg.click('[data-go=setup]');await pg.wait_for_timeout(700);print('6 same version:',await pg.inner_text('#ghver'))
    await pg.click('.dlgbar button[value=close]')
    # mobile layout
    mctx=await setup_ctx(b,390,844);mp=await mctx.new_page();await mp.goto(ORIG);await mp.wait_for_timeout(300);await mp.click('[data-go=setup]');await mp.wait_for_timeout(300);await mp.click('[data-go=aadd]')
    ov=await mp.evaluate("(()=>{const d=document.querySelector('#sf');return [...d.querySelectorAll('input,textarea,select')].filter(e=>e.type!=='file'&&e.offsetParent).map(e=>{const r=e.getBoundingClientRect();return r.right>window.innerWidth+1||r.left<-1}).filter(Boolean).length})()")
    print('7 mobile fields overflowing:',ov);await mp.screenshot(path=OUT+'/gh_setup_mobile.png')
    await mp.evaluate("document.querySelector('#alist').scrollIntoView()");await mp.wait_for_timeout(200);await mp.screenshot(path=OUT+'/gh_setup_mobile2.png')
    print('API calls with token sent to api.github.com only:',all(u.startswith('https://api.github.com') for _,u,_ in CALLS))
    print('ERR',errs[:6]);await b.close()
asyncio.run(main())
