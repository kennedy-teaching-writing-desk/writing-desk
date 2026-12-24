import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
# Citation styles (MLA, APA, Chicago): instructor setting, button label, PDF first page, headers, source-list title
# Also the live page count, checked against the PDF itself.
import asyncio,re,subprocess
from playwright.async_api import async_playwright
def pdftext(f,page=None):
    a=['pdftotext','-layout']+(['-f',str(page),'-l',str(page)] if page else [])+[f,'-'];return subprocess.run(a,capture_output=True,text=True).stdout
def pages(f):return int(re.search(r'Pages:\s+(\d+)',subprocess.run(['pdfinfo',f],capture_output=True,text=True).stdout).group(1))
def boldfonts(f,pg=1):return 'Bold' in subprocess.run(['pdffonts','-f',str(pg),'-l',str(pg),f],capture_output=True,text=True).stdout
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(accept_downloads=True,viewport={'width':1366,'height':900});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.goto('http://localhost:8791/index.html');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(400)
    async def style(v):
      await pg.click('[data-go=setup]');await pg.wait_for_timeout(300);await pg.click('#stt-set');await pg.select_option('#sf select[name=cite]',v);await pg.click('.dlgbar button[value=close]');await pg.wait_for_timeout(300)
    async def write(src_title):
      await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(300)
      if not await pg.input_value('#name'):
        await pg.fill('#name','Pat Doe');await pg.fill('#title','Thresholds')
        await pg.click('#body');await pg.keyboard.type('The body of the essay begins here and runs on for a while. ')
    async def pdf(n):
      async with pg.expect_download() as dl: await pg.click('.toolbar [data-go=pdf]')
      d=await dl.value;f=OUT+'/'+n;await d.save_as(f);return f
    res={}
    for v in ['mla','apa','chicago']:
      await style(v);await write(v);await pg.click('#rt-insert')
      lab=await pg.evaluate("document.querySelector('[data-cmd=wc]').firstChild.textContent");res[v]=lab
      if v=='mla':
        await pg.click('#body');await pg.keyboard.press('Control+End');await pg.click('[data-cmd=wc]');await pg.keyboard.type('Sources');await pg.keyboard.press('Enter');await pg.keyboard.type('Doe, Pat. A Book. Press, 2020.')
      f=await pdf(f'cite_{v}.pdf');n=pages(f)
      p1=pdftext(f,1);p2=pdftext(f,2)
      print(f'{v}: button "{lab}" | pages {n} | page 1 lines:',[l.strip() for l in p1.splitlines() if l.strip()][:7])
      print(f'{v}: page 2 first lines:',[l.strip() for l in p2.splitlines() if l.strip()][:3])
      subprocess.run(['pdftoppm','-r','40','-png','-f','1','-l','2',f,OUT+f'/cite_{v}'])
      await pg.click('.wtop [data-go=home]');await pg.wait_for_timeout(200)
    print('labels:',res)
    # page count against the PDF
    await style('mla');await write('mla')
    async def cnt():
      await pg.wait_for_timeout(2600);t=await pg.inner_text('#pgw');m=re.search(r'(\d+) page',t);return int(m.group(1)) if m else 0
    c1=await cnt();f=await pdf('count1.pdf');rec=pages(f)-c1
    print('K count shown:',c1,'| PDF pages:',pages(f),'| the rest is the writing record:',rec)
    await pg.click('#body');await pg.keyboard.press('Control+End')
    for i in range(6):await pg.keyboard.type('A longer paragraph that adds a good deal of text to the page so it grows. '*6);await pg.keyboard.press('Enter')
    c2=await cnt();f2=await pdf('count2.pdf')
    print('K after more text:',c2,'| PDF pages minus record:',pages(f2)-rec,'| mismatch (bad if True):',c2!=pages(f2)-rec)
    await pg.click('#rt-layout');await pg.select_option('#lsp','1');c3=await cnt();f3=await pdf('count3.pdf')
    print('K single spaced:',c3,'| mismatch (bad if True):',c3!=pages(f3)-rec,'| not fewer (bad if True):',not c3<c2)
    await pg.select_option('#lsp','2');await pg.click('[data-go=menu]');await pg.click('#menu input[name=font][value=dyslexic]');await pg.keyboard.press('Escape');c4=await cnt();f4=await pdf('count4.pdf')
    print('K OpenDyslexic font:',c4,'| mismatch (bad if True):',c4!=pages(f4)-rec)
    await pg.click('.wtop [data-go=home]');await pg.wait_for_timeout(200);await style('apa');await write('apa');c5=await cnt();f5=await pdf('count5.pdf')
    print('K APA with title page:',c5,'| mismatch (bad if True):',c5!=pages(f5)-rec)
    print('ERR' if errs else 'errors:',errs);await b.close()
asyncio.run(main())
