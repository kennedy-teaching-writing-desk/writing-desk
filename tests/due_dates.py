import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
import asyncio,json,base64,os,mimetypes,re,sys
sys.path.insert(0,'/tmp');import importlib.util
spec=importlib.util.spec_from_file_location('tgh',os.path.join(HERE,'lib_github_mock.py'));src=open(os.path.join(HERE,'lib_github_mock.py')).read().split('async def main')[0];g={};exec(src,g)
SERVER_DATE={'v':'Mon, 01 Feb 2027 12:00:00 GMT'}
orig_site=g['site']
async def site(route):
    u=route.request.url
    if '/version.json' in u:
        return await route.fulfill(status=200,body='{"v":"x"}',content_type='application/json',headers={'Date':SERVER_DATE['v']})
    return await orig_site(route)
g['site']=site
async def ctxf(b,w=1280,h=900,dev=None):
    ctx=await b.new_context(service_workers='block',viewport={'width':w,'height':h})
    await ctx.route(g['ORIG']+'**',site);await ctx.route('https://api.github.com/**',g['api'])
    if dev: await ctx.add_init_script(f"(()=>{{const real=Date.now;const d0={dev}-real();Date.now=()=>real()+d0}})()")
    return ctx
ORIG=g['ORIG']
async def main():
  from playwright.async_api import async_playwright
  async with async_playwright() as p:
    b=await p.chromium.launch(timezone_id='America/New_York') if False else await p.chromium.launch();errs=[]
    ctx=await ctxf(b);pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append('I:'+str(e)[:200]))
    await pg.goto(ORIG);await pg.wait_for_timeout(500)
    await pg.click('[data-go=setup]');await pg.wait_for_timeout(300);await pg.fill('#sf [name=course]','ENG 101')
    long='Write about a threshold you crossed. '*12
    rows=[('Essay 1','01/15/27','14:30',True,long),('Essay 2','02/20/27','',True,'Short prompt.'),('Essay 3','13/45/27','',False,'Bad date.')]
    for n,(t,d,tm,h,pr) in enumerate(rows):
        await pg.click('[data-go=aadd]');await pg.fill(f'input[data-a="{n}"][data-f=title]',t);await pg.fill(f'input[data-a="{n}"][data-f=dd]',d)
        if tm: await pg.fill(f'input[data-a="{n}"][data-f=dt]',tm)
        if h: await pg.check(f'input[data-a="{n}"][data-f=hide]')
        await pg.fill(f'.pted[data-a="{n}"]',pr)
    print('A bad-date note:',await pg.inner_text('#dn2'),'| good note:',await pg.inner_text('#dn0'))
    await pg.fill('#ghtok','github_pat_GOOD12345678901234567890');await pg.click('[data-go=ghtok]');await pg.wait_for_timeout(300)
    await pg.click('[data-go=ghpub]');await pg.wait_for_timeout(500);await pg.click('[data-go=mklink]');await pg.wait_for_timeout(400);link=await pg.input_value('#cllink')
    await pg.click('.dlgbar button[value=close]');await pg.wait_for_timeout(300)
    doc=json.loads(list(g['STORE'].values())[-1]['content']);print('B published:',[(a['title'],a.get('dd'),a.get('dt'),a.get('tz'),a.get('hide'),a.get('due')) for a in doc['assignments']])
    print('C instructor home (server date 02/01/27):',await pg.evaluate("[...document.querySelectorAll('.card .meta')].map(m=>m.textContent).filter(t=>t.startsWith('Due'))"))
    # student, device clock set to 2026 (before everything), server says 02/01/27 -> Essay 1 hidden
    sctx=await ctxf(b,dev=1767225600000);sp=await sctx.new_page();sp.on('pageerror',lambda e:errs.append('S:'+str(e)[:200]))
    await sp.goto(link);await sp.wait_for_timeout(900)
    print('D student, device clock 01/01/26, server 02/01/27:',await sp.evaluate("[...document.querySelectorAll('.card h3')].map(h=>h.textContent)"),await sp.evaluate("[...document.querySelectorAll('.card .meta')].map(m=>m.textContent)"))
    print('E More button visible for long prompt:',await sp.evaluate("[...document.querySelectorAll('.more')].map(b=>!b.hidden)"))
    h0=await sp.evaluate("document.querySelector('.aprompt').clientHeight")
    # Essay 1 is hidden; long prompt was Essay 1 -> check with instructor page instead
    await pg.reload();await pg.wait_for_timeout(800)
    btn=pg.locator('.more:visible').first;h0=await pg.evaluate("document.getElementById('ap0').clientHeight");await btn.click();h1=await pg.evaluate("document.getElementById('ap0').clientHeight")
    print('F instructor long prompt: more visible, height',h0,'->',h1,'| button now:',await btn.inner_text(),'| aria-expanded',await btn.get_attribute('aria-expanded'))
    # server time moves past Essay 2 (02/20/27 23:59 ET) -> hidden after re-sync; device clock far future irrelevant
    SERVER_DATE['v']='Sun, 21 Feb 2027 06:00:00 GMT'
    sctx2=await ctxf(b,dev=1893456000000);sp2=await sctx2.new_page();await sp2.goto(link);await sp2.wait_for_timeout(900)
    print('G server 02/21/27 01:00 ET:',await sp2.evaluate("[...document.querySelectorAll('.card h3')].map(h=>h.textContent)"))
    SERVER_DATE['v']='Sun, 21 Feb 2027 04:00:00 GMT'
    sctx3=await ctxf(b,dev=1893456000000);sp3=await sctx3.new_page();await sp3.goto(link);await sp3.wait_for_timeout(900)
    print('H server 02/20/27 11:00 PM ET (device clock says 2030):',await sp3.evaluate("[...document.querySelectorAll('.card h3')].map(h=>h.textContent)"))
    print('ERR',[e for e in errs][:5]);await b.close()
asyncio.run(main())
