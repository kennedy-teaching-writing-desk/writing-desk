import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
import asyncio
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page(viewport={'width':1366,'height':768});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.goto('http://localhost:8791/index.html');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(300)
    await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(400)
    await pg.click('#body');await pg.keyboard.type('Some words to work with. ')
    h0=await pg.evaluate("document.querySelector('.toolbar').getBoundingClientRect().height");top0=await pg.evaluate("document.querySelector('#body').getBoundingClientRect().top")
    await pg.click('#rt-view');await pg.wait_for_timeout(100);await pg.click('[data-cmd=focus]');await pg.wait_for_timeout(300)
    await pg.evaluate('window.scrollTo(0,0)')
    h1=await pg.evaluate("document.querySelector('.toolbar').getBoundingClientRect().height");top1=await pg.evaluate("document.querySelector('#body').getBoundingClientRect().top")
    print(f'toolbar {h0:.0f}px -> {h1:.0f}px | writing starts at {top0:.0f}px -> {top1:.0f}px')
    await pg.screenshot(path=OUT+'/focus_slim.png')
    await pg.click('#rt-home');await pg.wait_for_timeout(150)
    print('home tools open:',await pg.evaluate("getComputedStyle(document.querySelector('.rpanes')).display"),'| expanded:',await pg.get_attribute('#rt-home','aria-expanded'))
    await pg.screenshot(path=OUT+'/focus_drop.png')
    # bold via dropdown on selected text
    await pg.evaluate("(()=>{const b=document.getElementById('body');const r=document.createRange();r.selectNodeContents(b.firstChild||b);getSelection().removeAllRanges();getSelection().addRange(r)})()")
    await pg.click('#rp-home [data-cmd=bold]');await pg.wait_for_timeout(100)
    print('bold applied:','<b>' in await pg.inner_html('#body') or '<strong>' in await pg.inner_html('#body'))
    await pg.click('#body');await pg.wait_for_timeout(100)
    print('closed after clicking page:',await pg.evaluate("getComputedStyle(document.querySelector('.rpanes')).display"))
    await pg.click('#rt-insert');await pg.click('#rt-insert');print('same tab again closes:',await pg.evaluate("getComputedStyle(document.querySelector('.rpanes')).display"))
    await pg.click('#rt-review');await pg.keyboard.press('Escape');await pg.wait_for_timeout(100)
    print('Escape closes tools, stays in focus:',await pg.evaluate("getComputedStyle(document.querySelector('.rpanes')).display"),await pg.evaluate("document.documentElement.classList.contains('focusmode')"))
    await pg.click('#body');await pg.keyboard.press('Escape');await pg.wait_for_timeout(100)
    print('second Escape leaves focus:',not await pg.evaluate("document.documentElement.classList.contains('focusmode')"),'| ribbon back:',await pg.evaluate("getComputedStyle(document.querySelector('.rpanes')).display"))
    print('ERR',errs);await b.close()
asyncio.run(main())
