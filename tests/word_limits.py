import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
# Word limits (instructor setup, student page, PDF record line, checker column) and the checker's CSV download
import asyncio,csv,io,re,subprocess
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(accept_downloads=True,viewport={'width':1366,'height':900});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.goto('http://localhost:8791/index.html');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(400)
    await pg.click('[data-go=setup]');await pg.wait_for_timeout(300);await pg.click('#stt-asg');await pg.wait_for_timeout(100)
    if not await pg.is_visible('input[data-a="0"][data-f=wmin]'): await pg.click('#as0');await pg.wait_for_timeout(100)
    await pg.fill('input[data-a="0"][data-f=wmin]','20');await pg.fill('input[data-a="0"][data-f=wmax]','10');await pg.wait_for_timeout(100)
    print('A max below min note:',await pg.inner_text('#wl0'))
    await pg.fill('input[data-a="0"][data-f=wmax]','30');await pg.wait_for_timeout(100)
    print('A summary:',await pg.inner_text('#as0 .ad'))
    await pg.click('[data-go=aadd]');await pg.fill('input[data-a="1"][data-f=title]','No limit essay');await pg.wait_for_timeout(100)
    await pg.click('.dlgbar button[value=close]');await pg.wait_for_timeout(300)
    print('B card length line:',await pg.evaluate("[...document.querySelectorAll('.card')].map(c=>(c.querySelector('h3').textContent+': '+([...c.querySelectorAll('.meta')].map(m=>m.textContent).find(t=>t.startsWith('Length'))||'none')))"))
    await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(300);await pg.fill('#name','Pat Doe')
    await pg.click('#body');await pg.keyboard.type('one two three four five six seven eight nine ten ');await pg.wait_for_timeout(300)
    print('C under:',await pg.inner_text('#limw'),'| marked:',await pg.get_attribute('#limw','class'))
    await pg.keyboard.type(' '.join(['more']*15)+' ');await pg.wait_for_timeout(300)
    print('C within:',await pg.inner_text('#limw'),'| marked (bad if limbad):',await pg.get_attribute('#limw','class'))
    async def pdf(name):
      async with pg.expect_download() as dl: await pg.click('.toolbar [data-go=pdf]')
      d=await dl.value;f=OUT+'/'+name;await d.save_as(f);return f
    f_ok=await pdf('limit_within.pdf')
    await pg.click('#body');await pg.keyboard.press('Control+End');await pg.keyboard.type(' '.join(['extra']*12)+' ');await pg.wait_for_timeout(300)
    print('C over:',await pg.inner_text('#limw'))
    f_over=await pdf('limit_over.pdf')
    t=subprocess.run(['pdftotext','-layout',f_over,'-'],capture_output=True,text=True).stdout
    print('D PDF record line:',re.search(r'Word limit:[^\n]*',t).group(0) if 'Word limit' in t else 'MISSING (bad if True): True')
    # no limit: no line
    await pg.click('.wtop [data-go=home]');await pg.wait_for_timeout(200);await pg.click('[data-go=write][data-i="1"]');await pg.wait_for_timeout(300)
    await pg.click('#body');await pg.keyboard.type('Short text with no limit. ');await pg.wait_for_timeout(300)
    print('E no limit, status empty:',repr(await pg.inner_text('#limw')))
    f_none=await pdf('limit_none.pdf');t2=subprocess.run(['pdftotext',f_none,'-'],capture_output=True,text=True).stdout
    print('E no-limit PDF has no limit line (bad if True):','Word limit' in t2)
    # checker
    await pg.click('.wtop [data-go=home]');await pg.wait_for_timeout(200);await pg.click('[data-go=setup]');await pg.wait_for_timeout(300);await pg.click('#stt-chk');await pg.wait_for_timeout(100)
    await pg.set_input_files('#bcfile',[f_ok,f_over,f_none]);await pg.wait_for_timeout(1500)
    rows=await pg.evaluate("[...document.querySelectorAll('.bct tbody tr')].map(r=>[...r.cells].slice(0,3).map(c=>c.innerText.replace(/\\n/g,' / ')).join(' | '))")
    for r in rows: print('F checker:',r)
    await pg.screenshot(path=OUT+'/limit_checker.png',full_page=False)
    async with pg.expect_download() as dl: await pg.click('[data-go=bccsv]')
    d=await dl.value;cf=OUT+'/limit_check.csv';await d.save_as(cf);print('G file name:',d.suggested_filename)
    raw=open(cf,encoding='utf-8-sig').read();R=list(csv.reader(io.StringIO(raw)))
    print('G header:',R[0][:8]);[print('G row:',r[1],r[4],r[5],r[6],r[11]) for r in R[1:]]
    # CSV formula guard: a student name that looks like a formula
    await pg.evaluate("1")
    print('ERR' if errs else 'errors:',errs);await b.close()
  # formula guard checked with the page's own function in a fresh page
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page();await pg.goto('http://localhost:8791/index.html');await pg.wait_for_timeout(300)
    src=open(os.path.join(os.environ.get('WD_ROOT',os.path.dirname(HERE)),'index.html'),encoding='utf-8').read()
    fn=re.search(r"function csvCell\(v\)\{.*?\n",src).group(0)
    print('H formula guard:',await pg.evaluate("(()=>{"+fn+";return [csvCell('=HYPERLINK(\"x\")'),csvCell('+1'),csvCell('a,b'),csvCell('plain')]})()"))
    await b.close()
asyncio.run(main())
