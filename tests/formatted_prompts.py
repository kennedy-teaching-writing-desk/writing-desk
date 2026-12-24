import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
import asyncio
from playwright.async_api import async_playwright
P=open(os.path.join(HERE,'fixtures','blogprompt.txt')).read()
GD='<meta charset="utf-8"><b style="font-weight:normal;" id="docs-internal-guid-1"><p dir="ltr"><span style="font-weight:700;">Due Friday.</span><span style="font-weight:400;"> Read </span><span style="font-style:italic;">The Killing Joke</span><span> first.</span></p><ul><li><p><span>Point one</span></p></li><li><p><span style="text-decoration:underline;">Point two</span></p></li></ul></b>'
BAD='<p onclick="alert(1)">Hi <img src=x onerror="window.__pwn=1"><script>window.__pwn=2</script><a href="javascript:alert(3)">link</a><iframe src="https://example.com"></iframe><b style="color:red" class="x">bold</b></p>'
async def paste(pg,sel,html):
    await pg.evaluate("""([s,h])=>{const el=document.querySelector(s);el.focus();const r=document.createRange();r.selectNodeContents(el);r.collapse(false);const g=getSelection();g.removeAllRanges();g.addRange(r);const dt=new DataTransfer();dt.setData('text/html',h);dt.setData('text/plain','x');el.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}))}""",[sel,html])
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page(viewport={'width':1280,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    pg.on('dialog',lambda d:(errs.append('DIALOG '+d.message),asyncio.ensure_future(d.dismiss())))
    await pg.goto('http://localhost:8791/index.html');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(300)
    await pg.click('header [data-go=setup]');await pg.wait_for_timeout(300)
    await pg.evaluate("document.querySelectorAll('#alist details').forEach(d=>d.open=true)")
    ed='#alist details:first-child .pted'
    await pg.evaluate(f"document.querySelector('{ed}').innerHTML=''")
    await paste(pg,ed,GD);await pg.wait_for_timeout(100)
    await pg.click(ed);await pg.keyboard.press('Control+End');await pg.keyboard.press('Enter');await pg.keyboard.type('Then write ')
    await pg.click('#alist details:first-child [data-pt=bold]');await pg.keyboard.type('150 words');await pg.click('#alist details:first-child [data-pt=bold]');await pg.keyboard.type('.')
    await paste(pg,ed,BAD);await pg.wait_for_timeout(100)
    print('editor html:',(await pg.inner_html(ed))[:700])
    # second assignment: plain blog prompt in textarea-less editor via typing plain paste
    await pg.click('[data-go=aadd]');await pg.keyboard.type('Blog 1');await pg.wait_for_timeout(200)
    await pg.evaluate("document.querySelectorAll('#alist details').forEach(d=>d.open=true)")
    await pg.evaluate("""p=>{const el=document.querySelector('#alist details:last-child .pted');el.focus();const dt=new DataTransfer();dt.setData('text/plain',p);el.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}))}""",P)
    await pg.click('#sf .dlgbar button[value=close]');await pg.wait_for_timeout(300)
    print('pwn:',await pg.evaluate("window.__pwn||0"))
    await pg.screenshot(path=OUT+'/ptx_home.png',full_page=True)
    await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(400)
    print('student ptx:',(await pg.inner_html('.ptx'))[:600])
    await pg.evaluate('window.scrollTo(0,0)');await pg.screenshot(path=OUT+'/ptx_open.png')
    await pg.click('#pdet>summary');await pg.wait_for_timeout(100);print('closed:',not await pg.evaluate("document.getElementById('pdet').open"))
    await pg.screenshot(path=OUT+'/ptx_shut.png')
    await pg.click('.prompt [data-v=assign]');await pg.wait_for_timeout(200);print('pane:',(await pg.inner_html('.asgp'))[:200])
    await pg.click('[data-go=home]');await pg.wait_for_timeout(300);await pg.click('[data-go=write][data-i="1"]');await pg.wait_for_timeout(400)
    await pg.click('#pdet>summary');await pg.wait_for_timeout(100)
    print('blog paragraphs:',await pg.evaluate("document.querySelectorAll('.ptx p').length"),'| box scrolls:',await pg.evaluate("(e=>e.scrollHeight>e.clientHeight)(document.querySelector('.ptx'))"))
    await pg.evaluate('window.scrollTo(0,0)');await pg.screenshot(path=OUT+'/ptx_blog.png')
    # paste of prompt text still declined
    print('ERR',errs[:5]);await b.close()
asyncio.run(main())
