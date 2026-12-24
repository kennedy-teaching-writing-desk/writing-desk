import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
import asyncio,json
from playwright.async_api import async_playwright
U='http://localhost:8791/index.html'
EVIL='<p>ok <span style="background-color: url(javascript:alert(1)); color: rgb(1,2,3)">a</span><span style="color: expression(alert(2))">b</span><span class="fn evil" onclick="window.pwn=1">c<img src=x onerror="window.pwn=2"></span></p><table class="tbl x" onmouseover="window.pwn=3"><tr><td class="al-c bad" style="background-image:url(https://example.com/x.png)">d</td></tr></table><hr class="pb" onclick="window.pwn=4"><p class="al-j in9 in2 zz">e</p><svg><script>window.pwn=5</script></svg>'
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(accept_downloads=True,viewport={'width':1280,'height':900});pg=await ctx.new_page();errs=[]
    pg.on('pageerror',lambda e:errs.append(str(e)[:300]))
    await pg.goto(U);await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(300)
    # 1. hostile work-in-progress file: html, notes, layout, goal
    wip={'app':'writing-desk','drafts':{'free':{'title':'T','html':EVIL,'at':9e12,'log':{},'ops':[],'base':'','notes':[{'q':'<img src=x onerror=window.pwn=6>','t':'</textarea><img src=x onerror=window.pwn=7>'},'junk',None],'lay':{'sz':99,'sp':'2; background:red','mg':-5},'goal':'1e9'}},'sig':'bad'}
    open(OUT+'/evil_wip.json','w').write(json.dumps(wip))
    await pg.set_input_files('#imp',OUT+'/evil_wip.json');await pg.wait_for_timeout(600)
    html=await pg.evaluate("document.getElementById('body')&&document.getElementById('body').innerHTML")
    print('1 html:',html)
    print('1 lay/goal:',await pg.evaluate("[lsz.value,lsp.value,lmg.value,goal.value].join(',')"))
    await pg.click('[data-rt=review]');await pg.click('[data-v=notes]');await pg.wait_for_timeout(200)
    print('1 notes rendered:',await pg.evaluate("[...document.querySelectorAll('.notes li')].map(l=>l.querySelector('textarea').value+' | q='+(l.querySelector('.nq')||{}).textContent)"))
    await pg.hover('#body table td');await pg.wait_for_timeout(100)
    print('1 pwn:',await pg.evaluate('window.pwn'))
    # 2. script injection into the body is still reverted
    await pg.click('#body');await pg.keyboard.press('End');await pg.wait_for_timeout(200)
    await pg.evaluate("document.querySelector('#body p').append(' AI TEXT')");await pg.wait_for_timeout(200)
    print('2 injected text kept (bad if True):',await pg.evaluate("document.getElementById('body').innerText.includes('AI TEXT')"))
    # 3. synthetic clicks on ribbon buttons are ignored
    before=await pg.evaluate("document.getElementById('body').innerText")
    await pg.evaluate("document.querySelector('[data-rt=insert]').click()")
    await pg.evaluate("for(let i=0;i<5;i++)document.querySelector('[data-cmd=sym][data-v=\"é\"]').click()")
    print('3 synthetic sym clicks changed text (bad if True):',(await pg.evaluate("document.getElementById('body').innerText"))!=before)
    # 4. find/replace: script-set replacement refused; pasted replacement refused; typed works
    await pg.click('#body');await pg.keyboard.press('Control+h');await pg.fill('#fd','ok');await pg.wait_for_timeout(200)
    await pg.evaluate("document.getElementById('rp').value='An essay written by a machine and dropped in.'")
    await pg.click('[data-cmd=frepall]');await pg.wait_for_timeout(200)
    print('4a script value used (bad if True):',await pg.evaluate("document.getElementById('body').innerText.includes('machine')"),'|',await pg.text_content('#fstat'))
    await pg.evaluate("document.getElementById('rp').value=''")
    await pg.evaluate("navigator.clipboard&&0");await pg.focus('#rp')
    await pg.evaluate("""(()=>{const dt=new DataTransfer();dt.setData('text/plain','PASTED ESSAY TEXT');document.getElementById('rp').dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}))})()""")
    print('4b paste blocked, rp value:',repr(await pg.input_value('#rp')))
    await pg.fill('#rp','');await pg.click('#rp');await pg.keyboard.type('fine',delay=20)
    await pg.click('[data-cmd=frepall]');await pg.wait_for_timeout(200)
    await pg.wait_for_timeout(1000);print('4c typed:',await pg.text_content('#fstat'))
    ops=await pg.evaluate("JSON.parse(localStorage.getItem(Object.keys(localStorage).find(k=>k.endsWith('d-free')))).ops.filter(o=>o[4]==='r').length")
    print('4d replay ops flagged r:',ops)
    # 5. PDF from the hostile draft builds and has no highlight from probe color
    await pg.fill('#name','Eve')
    async with pg.expect_download() as dl: await pg.click('.tact [data-go=pdf]')
    d=await dl.value;await d.save_as(OUT+'/ribsec.pdf');print('5 pdf ok')
    # 6. locked font: select disabled
    print('ERR',errs);await b.close()
asyncio.run(main())
