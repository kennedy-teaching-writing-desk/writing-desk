import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
import asyncio,json,os
src=open(os.path.join(HERE,'lib_github_mock.py')).read().split('async def main')[0];g={};exec(src,g)
ORIG=g['ORIG'];STORE=g['STORE']
async def ctxf(b,w=1280,h=900):
    ctx=await b.new_context(service_workers='block',viewport={'width':w,'height':h},accept_downloads=True)
    await ctx.route(ORIG+'**',g['site']);await ctx.route('https://api.github.com/**',g['api']);return ctx
async def wait_setup(pg):
    await pg.wait_for_selector('#sf',timeout=8000);await pg.wait_for_timeout(200)
async def main():
  from playwright.async_api import async_playwright
  async with async_playwright() as p:
    b=await p.chromium.launch();errs=[]
    ctx=await ctxf(b);pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append('I:'+str(e)[:200]))
    await pg.goto(ORIG);await pg.wait_for_timeout(400)
    await pg.click('[data-go=setup]');await wait_setup(pg)
    await pg.fill('#sf [name=course]','ENG 101');await pg.click('[data-go=aadd]');await pg.fill('input[data-a="0"][data-f=title]','101 Essay 1')
    await pg.fill('#pin1','correct horse battery');await pg.fill('#pin2','correct horse battery');await pg.click('[data-go=pinset]');await pg.wait_for_timeout(1500)
    await pg.fill('#ghtok','github_pat_GOOD12345678901234567890');await pg.click('[data-go=ghtok]');await pg.wait_for_timeout(300)
    await pg.click('[data-go=ghpub]');await pg.wait_for_timeout(400);await pg.click('[data-go=mklink]');await pg.wait_for_timeout(400);linkA=await pg.input_value('#cllink')
    print('1 class A published, pick list:',await pg.evaluate("[...document.querySelectorAll('#clpick option')].map(o=>o.textContent)"))
    # new class (reload, setup should reopen without passcode prompt)
    await pg.click('[data-go=clnew]');await wait_setup(pg)
    print('2 after New class: course field =',await pg.input_value('#sf [name=course]'),'| passcode asked again:',await pg.evaluate("!!document.getElementById('pinin')"))
    await pg.fill('#sf [name=course]','ENG 102');await pg.click('[data-go=aadd]');await pg.fill('input[data-a="0"][data-f=title]','102 Essay 1')
    await pg.click('[data-go=ghpub]');await pg.wait_for_timeout(400);await pg.click('[data-go=mklink]');await pg.wait_for_timeout(400);linkB=await pg.input_value('#cllink')
    print('2 pick list:',await pg.evaluate("[...document.querySelectorAll('#clpick option')].map(o=>o.textContent+(o.selected?'*':''))"))
    # copy class B
    await pg.click('[data-go=clclone]');await wait_setup(pg)
    print('3 copy: course =',await pg.input_value('#sf [name=course]'),'| assignments:',await pg.evaluate("[...document.querySelectorAll('[data-f=title]')].map(i=>i.value)"))
    keys=await pg.evaluate("Object.values(JSON.parse(localStorage.getItem('desk-global-classes'))).map(c=>[c.course,c.key,!!(c.pin&&c.pin.h)])");print('3 keys distinct:',len({k[1] for k in keys})==len(keys),'| all have passcode:',all(k[2] for k in keys))
    await pg.fill('#sf [name=course]','ENG 102 section 2')
    # switch back to ENG 101 via picker; edits to the copy kept
    await pg.select_option('#clpick',label='ENG 101');await wait_setup(pg)
    print('4 switched: course =',await pg.input_value('#sf [name=course]'),'| list:',await pg.evaluate("[...document.querySelectorAll('#clpick option')].map(o=>o.textContent)"))
    await pg.click('.dlgbar button[value=close]');await pg.wait_for_timeout(300)
    print('4 home shows only ENG 101:',await pg.evaluate("[...document.querySelectorAll('.card h3')].map(h=>h.textContent)"),'| h1',await pg.inner_text('h1'))
    # copy assignment from 101 to 102 and section 2, with publish
    await pg.click('[data-go=setup]');await wait_setup(pg)
    await pg.click('[data-go=acopy][data-i="0"]');await pg.check('#acp0 .acpc >> nth=0');await pg.check('#acp0 .acpc >> nth=1');await pg.click('[data-go=acopy2][data-i="0"]');await pg.wait_for_timeout(900)
    print('5 copy+publish:',await pg.inner_text('#acpm0'))
    files={json.loads(v['content'])['course']:[a['title'] for a in json.loads(v['content'])['assignments']] for v in STORE.values()};print('5 GitHub files:',files)
    # archive section 2
    await pg.select_option('#clpick',label='ENG 102 section 2');await wait_setup(pg);await pg.click('[data-go=clarch]');await wait_setup(pg)
    print('6 after archive, now editing:',await pg.input_value('#sf [name=course]'),'| active:',await pg.evaluate("[...document.querySelectorAll('#clpick > option')].map(o=>o.textContent)"),'| archived:',await pg.evaluate("[...document.querySelectorAll('#clpick optgroup option')].map(o=>o.textContent)"))
    # instructor file
    async with pg.expect_download() as dl: await pg.click('[data-go=insave]')
    d=await dl.value;await d.save_as(OUT+'/inst.json');ins=json.load(open(OUT+'/inst.json'));print('7 instructor file:',ins['app'],[c['course'] for c in ins['classes']],'| token in file:', 'ghtoken' in json.dumps(ins))
    # delete archived
    await pg.select_option('#clpick',label='ENG 102 section 2');await wait_setup(pg);await pg.click('[data-go=cldel]');await pg.click('[data-go=cldel2]');await wait_setup(pg)
    print('8 after delete:',await pg.evaluate("[...document.querySelectorAll('#clpick option')].map(o=>o.textContent)"))
    await pg.click('.dlgbar button[value=close]')
    # restore from instructor file on a fresh browser
    c2=await ctxf(b);p2=await c2.new_page();await p2.goto(ORIG);await p2.wait_for_timeout(300);await p2.click('[data-go=setup]');await wait_setup(p2)
    await p2.set_input_files('#insfile',OUT+'/inst.json');await wait_setup(p2);await p2.wait_for_timeout(1500)
    if await p2.query_selector('#pinin'):
        await p2.fill('#pinin','correct horse battery');await p2.click('#pinf button[type=submit]');await wait_setup(p2)
    print('9 restored on new browser:',await p2.evaluate("[...document.querySelectorAll('#clpick option')].map(o=>o.textContent)"))
    # students write in A and B, instructor checks both while on ENG 101... make it ENG 102
    pdfs=[]
    for lk,nm in [(linkA,'Ana Lopez'),(linkB,'Ben Cruz')]:
        sc=await ctxf(b);sp=await sc.new_page();sp.on('pageerror',lambda e:errs.append('S:'+str(e)[:200]));await sp.goto(lk);await sp.wait_for_timeout(700)
        await sp.click('[data-go=write][data-i="0"]');await sp.wait_for_timeout(300);await sp.fill('#name',nm);await sp.fill('#title','My essay');await sp.click('#body');await sp.keyboard.type('This is my essay for the course, typed by hand.',delay=20);await sp.wait_for_timeout(500)
        async with sp.expect_download(timeout=20000) as dl: await sp.click('[data-go=pdf]')
        d=await dl.value;f=OUT+f'/m_{nm.split()[0]}.pdf';await d.save_as(f);pdfs.append(f)
    await pg.reload();await pg.wait_for_timeout(400);await pg.click('[data-go=setup]');await wait_setup(pg)
    await pg.select_option('#clpick',label='ENG 102');await wait_setup(pg)
    await pg.set_input_files('#bcfile',pdfs);await pg.wait_for_timeout(2500)
    print('10 checker on ENG 102:',await pg.evaluate("[...document.querySelectorAll('.bct tbody tr')].map(r=>[...r.cells].slice(0,5).map(c=>c.innerText.replace(/\\n/g,' / ')).join(' | '))"))
    await pg.fill('#ver','Ana Lopez, '+'REC 0-0-0-0-0-AAAAAA');await pg.click('[data-go=verify]');await pg.wait_for_timeout(200)
    print('11 ERR',errs[:6]);await b.close()
asyncio.run(main())
