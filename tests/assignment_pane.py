import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
import asyncio
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();errs=[];ctx=await b.new_context(viewport={'width':1280,'height':900},permissions=['clipboard-read','clipboard-write']);pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.goto('http://localhost:8791/index.html');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(300)
    await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(300)
    await pg.click('.prompt [data-v=assign]');await pg.wait_for_timeout(150)
    print('pane:',await pg.text_content('#sidet'),'|',(await pg.text_content('#sidebody'))[:160])
    print('view button pressed:',await pg.get_attribute('#rp-view [data-v=assign]','aria-pressed'))
    await pg.click('#body');await pg.keyboard.type('My essay begins.',delay=5)
    # paste prompt text: declined quietly, not counted
    for txt,lab in [('Edit or replace this in Instructor setup.','prompt'),('Some essay text from a chatbot.','outside')]:
        await pg.evaluate("t=>{const dt=new DataTransfer();dt.setData('text/plain',t);document.getElementById('body').dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}))}",txt)
        await pg.wait_for_timeout(100)
        print(lab,'-> body:',await pg.evaluate("document.getElementById('body').innerText.trim()"),'| blocked:',await pg.evaluate("D_BLK=JSON.parse(localStorage.getItem(Object.keys(localStorage).find(k=>/d-/.test(k))||'{}'))") if False else '', await pg.evaluate("document.getElementById('sr')?.textContent||document.querySelector('[aria-live]')?.textContent"))
    await pg.wait_for_timeout(900)
    print('blocked count:',await pg.evaluate("(()=>{const k=Object.keys(localStorage).find(k=>/d-.*/.test(k)&&localStorage.getItem(k).includes('My essay'));return JSON.parse(localStorage.getItem(k)).log.blocked})()"))
    await pg.click('[data-rt=view]');await pg.click('[data-cmd=focus]');print('pane visible in focus:',await pg.evaluate("getComputedStyle(document.getElementById('side')).display"))
    await pg.screenshot(path=OUT+'/asg_focus.png');await pg.keyboard.press('Escape')
    await pg.click('.wtop [data-go=home]');await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(300)
    print('reopens with pane:',await pg.evaluate("!document.getElementById('side').hidden"),await pg.text_content('#sidet'))
    await pg.screenshot(path=OUT+'/asg_pane.png')
    await pg.click('#side [data-cmd=sideclose]');await pg.click('.wtop [data-go=home]');await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(300)
    print('stays closed after closing:',await pg.evaluate("document.getElementById('side').hidden"))
    await pg.click('.wtop [data-go=home]');await pg.click('[data-go=write][data-i="-1"]');await pg.wait_for_timeout(300);await pg.click('[data-rt=view]');await pg.click('#rp-view [data-v=assign]');print('blank page pane:',(await pg.text_content('#sidebody'))[:70])
    print('ERR',errs);await b.close()
asyncio.run(main())
