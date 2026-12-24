import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
import asyncio
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page(viewport={'width':1100,'height':900})
    await pg.goto('http://localhost:8791/index.html');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(300)
    for th in ['light','dark','contrast']:
        await pg.evaluate(f"document.documentElement.dataset.theme='{th}'")
        await pg.click('header [data-go=setup]');await pg.wait_for_timeout(300)
        await pg.evaluate("document.querySelectorAll('#alist details').forEach(d=>d.open=true)")
        el=pg.locator('#alist details:first-child .pted');await el.evaluate("e=>{e.innerHTML='<p>For this first blog, <b>bold</b> and <i>italic</i> text.</p>'}")
        cs=await el.evaluate("e=>{const c=getComputedStyle(e);return [c.color,c.backgroundColor]}")
        bc=await pg.locator('#alist details:first-child .ptbar button').first.evaluate("e=>getComputedStyle(e).color")
        print(th,cs,'button text',bc)
        await el.scroll_into_view_if_needed();await pg.locator('#alist details:first-child .pfield').screenshot(path=OUT+f'/pted_{th}.png')
        await pg.click('#sf .dlgbar button[value=close]');await pg.wait_for_timeout(200)
    await b.close()
asyncio.run(main())
