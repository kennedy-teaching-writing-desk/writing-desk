import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
import asyncio,subprocess
from playwright.async_api import async_playwright
async def pdf(pg,name):
    async with pg.expect_download() as dl: await pg.click('.toolbar [data-go=pdf]')
    d=await dl.value;f=OUT+f'/{name}.pdf';await d.save_as(f)
    return subprocess.run(['pdftotext','-layout',f,'-'],capture_output=True,text=True).stdout
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(accept_downloads=True);pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.goto('http://localhost:8791/index.html');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(300)
    await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(400)
    await pg.fill('#name','Ada Student')
    await pg.click('#body');await pg.keyboard.type('Moore wrote one Batman story.')
    await pg.click('#rt-insert');await pg.click('[data-cmd=fn]');await pg.keyboard.type('Alan Moore, The Killing Joke, 1988.');await pg.keyboard.press('Enter')
    await pg.keyboard.type(' Burton borrowed from it.')
    await pg.click('[data-cmd=fn]');await pg.keyboard.type('Tim Burton, Batman, 1989.');await pg.keyboard.press('Enter')
    await pg.keyboard.press('Enter');await pg.click('[data-cmd=wc]');await pg.keyboard.type('Works Cited');await pg.keyboard.press('Enter');await pg.keyboard.type('Moore, Alan. The Killing Joke. DC Comics, 1988.')
    await pg.wait_for_timeout(500)
    t1=await pdf(pg,'foot');print('--- FOOTNOTES PDF ---\n'+t1[:1400])
    await pg.click('#rt-layout');await pg.select_option('#lnt','e');await pg.wait_for_timeout(300)
    await pg.click('#rt-insert');print('button now:',(await pg.text_content('[data-cmd=fn]')).strip())
    t2=await pdf(pg,'end');print('--- ENDNOTES PDF ---\n'+t2[:1800])
    await pg.reload();await pg.wait_for_timeout(300);await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(400)
    print('kept after reload:',await pg.input_value('#lnt'))
    await pg.click('#rt-layout');await pg.select_option('#lnt','f');await pg.wait_for_timeout(300)
    t3=await pdf(pg,'back');print('back to footnotes same as first:',t3.replace(' ','')==t1.replace(' ',''))
    print('ERR',errs);await b.close()
asyncio.run(main())
