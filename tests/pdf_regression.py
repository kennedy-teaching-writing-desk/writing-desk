import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
import asyncio,subprocess
from playwright.async_api import async_playwright
HTML='<p>An <b>opening</b> paragraph with <i>italic words</i>, <u>underline</u>, x<sup>2</sup> and H<sub>2</sub>O that runs long enough to wrap across lines in the PDF output for comparison purposes here.</p><h2>A Heading</h2><blockquote>A block quote that is long enough to wrap onto a second line so the indentation shows clearly in the output.</blockquote><ul><li>bullet one that is long enough to wrap onto a second line in the PDF so we see the hang</li><li>bullet two</li></ul><ol><li>first</li><li>second</li></ol><p class="hang">Hanging paragraph text that is long enough to wrap onto a second line for the hanging indent check.</p><p class="wc">Works Cited</p><p class="hang">Bachelard, Gaston. The Poetics of Space. Translated by Maria Jolas, Beacon Press, 1994, with more words to wrap.</p>'
async def run(pg,url,out):
    await pg.goto(url);await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(300)
    await pg.click('[data-go=write][data-i="-1"]');await pg.wait_for_timeout(300)
    await pg.fill('#name','Ana Lopez');await pg.fill('#title','Thresholds')
    await pg.evaluate("h=>{const b=document.getElementById('body');window.__x=1}",HTML)
    # set via storage then reopen
    await pg.evaluate("h=>{const k=Object.keys(localStorage).find(k=>k.includes('d-free'))||null;}",HTML)
    await pg.click('.wtop [data-go=home]');await pg.wait_for_timeout(200)
    await pg.evaluate("h=>{const k=Object.keys(localStorage).find(k=>k.endsWith('d-free'));const v=JSON.parse(localStorage.getItem(k));v.html=h;localStorage.setItem(k,JSON.stringify(v))}",HTML)
    await pg.click('[data-go=write][data-i="-1"]');await pg.wait_for_timeout(300)
    async with pg.expect_download() as dl: await pg.click('.tact [data-go=pdf]')
    d=await dl.value;await d.save_as(out)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(accept_downloads=True);pg=await ctx.new_page()
    await run(pg,'http://localhost:8792/legacy/index.pre_ribbon.html',OUT+'/reg_old.pdf')
    await run(pg,'http://localhost:8791/index.html',OUT+'/reg_new.pdf')
    await b.close()
asyncio.run(main())
def body(f):
    t=subprocess.run(['pdftotext','-layout',f,'-'],capture_output=True,text=True).stdout
    return t.split('Writing record')[0]
o,n=body(OUT+'/reg_old.pdf'),body(OUT+'/reg_new.pdf')
print('IDENTICAL' if o==n else 'DIFF')
if o!=n:
    import difflib;print('\n'.join(difflib.unified_diff(o.splitlines(),n.splitlines(),lineterm='',n=0)))
