import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
import asyncio
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();errs=[]
    pg=await b.new_page();pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.goto('http://localhost:8791/index.html');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(500)
    await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(300);await pg.fill('#name','Ana Lopez');await pg.click('#body');await pg.keyboard.type('Draft on the old sample assignment.',delay=15);await pg.wait_for_timeout(900);await pg.click('[data-go=home]');await pg.wait_for_timeout(300)
    print('before:',await pg.evaluate("document.querySelector('.card').innerText.replace(/\\n/g,' | ')"))
    await pg.click('[data-go=setup]');await pg.wait_for_timeout(300)
    await pg.fill('input[data-a="0"][data-f=dd]','03/01/27');await pg.fill('input[data-a="0"][data-f=title]','Sample assignment, renamed');await pg.click('.dlgbar button[value=close]');await pg.wait_for_timeout(300)
    print('after date + rename:',await pg.evaluate("document.querySelector('.card').innerText.replace(/\\n/g,' | ')"))
    print('ERR',errs);await b.close()
asyncio.run(main())
