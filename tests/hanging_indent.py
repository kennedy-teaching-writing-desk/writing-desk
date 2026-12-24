import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
import asyncio,os
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(accept_downloads=True,viewport={'width':1200,'height':900});pg=await ctx.new_page();errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.goto('http://localhost:8790/index.html');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(400)
    await pg.click('[data-go=write][data-i="-1"]');await pg.wait_for_timeout(300)
    await pg.fill('#name','Ana Lopez');await pg.fill('#title','Thresholds')
    await pg.click('#body');await pg.keyboard.type('This essay argues that waiting rooms are thresholds where time thickens and identity waits to be called by name. '*2,delay=3)
    await pg.keyboard.press('Enter');await pg.keyboard.type('A paragraph that should hang for testing, long enough to wrap onto a second line in the PDF output here. '*2,delay=3)
    await pg.click('[data-rt=layout]');await pg.click('[data-cmd=hang]');await pg.wait_for_timeout(100)
    print('pressed state:',await pg.get_attribute('#rp-layout [data-cmd=hang]','aria-pressed'))
    await pg.click('[data-rt=insert]');await pg.click('[data-cmd=wc]');await pg.wait_for_timeout(100);await pg.keyboard.type('Works Cited',delay=5);await pg.keyboard.press('Enter')
    await pg.keyboard.type('Auge, Marc. Non-Places: Introduction to an Anthropology of Supermodernity. Translated by John Howe, Verso, 1995.',delay=3);await pg.keyboard.press('Enter')
    await pg.keyboard.type('Bachelard, Gaston. The Poetics of Space. Translated by Maria Jolas, Beacon Press, 1994.',delay=3)
    await pg.wait_for_timeout(900)
    html=await pg.evaluate("document.getElementById('body').innerHTML");print('classes:',[c for c in ['class="hang"','class="wc"'] if c in html],html.count('class="hang"'))
    await pg.screenshot(path=OUT+'/hang_screen.png',clip={'x':0,'y':200,'width':1200,'height':700})
    async with pg.expect_download() as dl: await pg.click('.tact [data-go=pdf]')
    d=await dl.value;await d.save_as(OUT+'/hang.pdf')
    await pg.click('.wtop [data-go=home]');await pg.reload();await pg.wait_for_timeout(300);await pg.click('[data-go=write][data-i="-1"]');await pg.wait_for_timeout(300)
    html2=await pg.evaluate("document.getElementById('body').innerHTML");print('after reload classes kept:',html2.count('class="hang"'),html2.count('class="wc"'))
    await pg.click('.wtop [data-go=home]');await pg.click('header [data-go=setup]');await pg.wait_for_timeout(300)
    await pg.set_input_files('#bcfile',OUT+'/hang.pdf');await pg.wait_for_timeout(1500)
    print('checker:',await pg.evaluate("[...document.querySelectorAll('.bct tbody tr')].map(r=>r.innerText.replace(/\\s+/g,' '))"))
    print('ERR',errs);await b.close()
asyncio.run(main())
