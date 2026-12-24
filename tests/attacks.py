import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
import asyncio,json,base64
g={};exec(open(os.path.join(HERE,'multi_class.py')).read().split('async def main()')[0],g)
ORIG=g['ORIG']
async def main():
  from playwright.async_api import async_playwright
  async with async_playwright() as p:
    b=await p.chromium.launch();errs=[]
    # A. student copy with a passcode in the link: can sessionStorage open instructor setup?
    cfg={'course':'ENG 101','key':'k123','id':'abc123','lk':'x','assignments':[{'title':'E1','prompt':'p'}],'pin':{'s':'salt','i':200000,'h':'deadbeef'}}
    link=ORIG+'#class='+base64.urlsafe_b64encode(json.dumps(cfg).encode()).decode().rstrip('=')
    c=await g['ctxf'](b);pg=await c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.goto(link);await pg.wait_for_timeout(500)
    await pg.evaluate("sessionStorage.setItem('desk-pinok','deadbeef')");await pg.reload();await pg.wait_for_timeout(500)
    await pg.click('[data-go=setup]');await pg.wait_for_timeout(400)
    print('A student bypass opens setup (bad if True):',await pg.evaluate("!!document.getElementById('sf')"),'| key visible:',await pg.evaluate("(document.querySelector('#sf [name=key]')||{}).value"))
    # B. hostile instructor file: __proto__ id, HTML course, overwriting an existing class
    c2=await g['ctxf'](b);p2=await c2.new_page();p2.on('pageerror',lambda e:errs.append('B:'+str(e)[:200]))
    await p2.goto(ORIG);await p2.wait_for_timeout(300);await p2.click('[data-go=setup]');await g['wait_setup'](p2)
    await p2.fill('#sf [name=course]','My real class');await p2.click('[data-go=aadd]');await p2.fill('input[data-a="0"][data-f=title]','Newest edit');await p2.click('.dlgbar button[value=close]');await p2.wait_for_timeout(200)
    real=await p2.evaluate("Object.values(JSON.parse(localStorage.getItem('desk-global-classes')))[0]")
    old=dict(real);old['assignments']=[{'title':'OLD BACKUP'}]
    evil={'app':'writing-desk-instructor','classes':[{'id':'__proto__','adm':'x','key':'k','course':'P'},{'id':'zz1','adm':'x','key':'k2','course':'<img src=x onerror=window.__q=1>','assignments':[{'title':'<svg onload=window.__q=2>'}]},old]}
    open(OUT+'/evil_inst.json','w').write(json.dumps(evil))
    await p2.click('[data-go=setup]');await g['wait_setup'](p2);await p2.set_input_files('#insfile',OUT+'/evil_inst.json');await p2.wait_for_timeout(2000)
    if not await p2.query_selector('#sf'): await p2.wait_for_timeout(1500)
    cls=await p2.evaluate("JSON.parse(localStorage.getItem('desk-global-classes'))")
    mine=[v for v in cls.values() if v.get('id')==real['id']][0]
    print('B overwrote newer local class with old backup (bad if True):',mine['assignments'][0]['title']=='OLD BACKUP','| xss fired:',await p2.evaluate("window.__q"),'| ids:',list(cls))
    # C. claude mode: opening setup with an older assignment and closing without edits -> false unpublished warning?
    p3=await b.new_page();await p3.add_init_script("window.claude={use:async k=>k==='artifact'?{publish:async d=>{}}:null}")
    await p3.goto('http://localhost:8791/index.html');await p3.evaluate("localStorage.clear()");await p3.reload();await p3.wait_for_timeout(400)
    await p3.click('[data-go=setup]');await p3.wait_for_timeout(300);print('C claude dirty right after opening (bad if text):',repr(await p3.inner_text('#pubdirty')))
    print('ERR',errs[:4]);await b.close()
asyncio.run(main())
