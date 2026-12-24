import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
import asyncio
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();errs=[]
    ctx=await b.new_context(viewport={'width':1280,'height':900});pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.add_init_script("window.__pub=null;window.claude={use:async k=>k==='artifact'?{publish:async d=>{window.__pub=d.length}}:k==='downloads'?{save:async()=>({})}:null}")
    await pg.goto('http://localhost:8791/index.html');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(500)
    await pg.click('[data-go=setup]');await pg.wait_for_timeout(300)
    print('bar buttons:',await pg.evaluate("[...document.querySelectorAll('.dlgbar button')].map(b=>b.textContent)"),'| GH section:',await pg.evaluate("!!document.getElementById('ghtok')"),'| share section:',await pg.evaluate("!!document.getElementById('cllink')"))
    await pg.click('[data-go=aadd]');await pg.fill('input[data-a="0"][data-f=title]','Essay 1');await pg.wait_for_timeout(100)
    print('dirty:',await pg.inner_text('#pubdirty'))
    await pg.click('.dlgbar button[value=close]');await pg.wait_for_timeout(300)
    print('home after close:',await pg.evaluate("[...document.querySelectorAll('.card h3')].map(h=>h.textContent)"),'| announced:',await pg.evaluate("[...document.querySelectorAll('[aria-live]')].map(e=>e.textContent).filter(Boolean).join(' | ')"))
    print('local classes stored (should be none on claude.ai):',await pg.evaluate("Object.keys(localStorage).filter(k=>k.includes('classes'))"))
    await pg.click('[data-go=setup]');await pg.wait_for_timeout(300);print('reopen keeps edit:',await pg.input_value('input[data-a="0"][data-f=title]'))
    await pg.click('[data-go=publish]');await pg.wait_for_timeout(400);print('publish called, bytes:',await pg.evaluate("window.__pub"),'|',await pg.inner_text('#pubst'))
    await pg.click('.dlgbar button[value=close]');await pg.click('[data-go=settings]');await pg.wait_for_timeout(300)
    await pg.screenshot(path=OUT+'/cl_settings.png',clip={'x':300,'y':40,'width':680,'height':420})
    print('ERR',errs[:4]);await b.close()
asyncio.run(main())
