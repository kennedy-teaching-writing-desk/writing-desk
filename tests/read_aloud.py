import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
# Read aloud on the Review tab: what is read, speed, Stop, and that the page and writing record are untouched
import asyncio
from playwright.async_api import async_playwright
STUB="""(()=>{window.__said=[];const ss={speak(u){__said.push({t:u.text,r:u.rate});setTimeout(()=>u.onend&&u.onend(),5)},cancel(){__said.push({t:'CANCEL'})},getVoices(){return[]}};Object.defineProperty(window,'speechSynthesis',{value:ss,configurable:true})})()"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(viewport={'width':1366,'height':800});await ctx.add_init_script(STUB);pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.goto('http://localhost:8791/index.html');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(300)
    await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(300)
    await pg.click('#body');await pg.keyboard.type('The first sentence is here. The second sentence follows it. ');await pg.wait_for_timeout(900)
    said=lambda:pg.evaluate("__said.filter(x=>x.t!=='CANCEL').map(x=>x.t).join('|')")
    rec=lambda:pg.evaluate("(()=>{const k=Object.keys(localStorage).find(k=>/-d-/.test(k));const v=JSON.parse(localStorage.getItem(k));return [v.ops.length,v.log.typed,v.log.deleted,v.html]})()")
    r0=await rec()
    await pg.click('#rt-review');await pg.wait_for_timeout(100)
    # 1 selection only
    await pg.evaluate("(()=>{const b=document.getElementById('body'),t=b.innerText,i=t.indexOf('The second');const w=document.createTreeWalker(b,4);let n,pos=0,sn,so,en,eo;while(n=w.nextNode()){const L=n.length;if(sn==null&&pos+L>i){sn=n;so=i-pos}if(pos+L>=i+10){en=n;eo=i+10-pos;break}pos+=L}const r=document.createRange();r.setStart(sn,so);r.setEnd(en,eo);getSelection().removeAllRanges();getSelection().addRange(r)})()")
    await pg.evaluate("__said=[]");await pg.click('[data-cmd=speak]');await pg.wait_for_timeout(200)
    print('1 selection read:',repr(await said()))
    # 2 from the caret to the end
    await pg.evaluate("(()=>{const b=document.getElementById('body'),t=b.innerText,i=t.indexOf('The second');const w=document.createTreeWalker(b,4);let n,pos=0;while(n=w.nextNode()){if(pos+n.length>i){const r=document.createRange();r.setStart(n,i-pos);r.collapse(true);getSelection().removeAllRanges();getSelection().addRange(r);break}pos+=n.length}})()")
    await pg.evaluate("__said=[]");await pg.click('[data-cmd=speak]');await pg.wait_for_timeout(200)
    print('2 from caret:',repr(await said()),'| finished note:',await pg.inner_text('#status'))
    # 3 speed, remembered
    await pg.select_option('#srate','1.25');await pg.evaluate("__said=[]");await pg.click('[data-cmd=speak]');await pg.wait_for_timeout(200)
    print('3 faster rate used:',await pg.evaluate("__said.filter(x=>x.r).map(x=>x.r)"))
    # 4 Stop
    await pg.evaluate("__said=[]");await pg.click('[data-cmd=hush]');await pg.wait_for_timeout(100)
    print('4 stop cancels:',await pg.evaluate("__said.some(x=>x.t==='CANCEL')"))
    # 5 keyboard shortcut and long text in pieces
    await pg.click('#body');await pg.keyboard.press('Control+End');await pg.keyboard.type(('A long clause without any stopping point and it keeps going '*8)+'. ');await pg.wait_for_timeout(800)
    await pg.keyboard.press('Control+Home');await pg.evaluate("__said=[]");await pg.keyboard.press('Control+Alt+r');await pg.wait_for_timeout(300)
    n=await pg.evaluate("__said.filter(x=>x.t!=='CANCEL').map(x=>x.t.length)");print('5 shortcut reads whole page in pieces:',len(n)>2,'| longest piece:',max(n),'(bad if True):',max(n)>220)
    # 6 page and record untouched by reading
    r1=await rec()
    print('6 reading changed nothing beyond typing (bad if True):',r1[0]-r0[0]<1 or 'long clause' not in r1[3])
    await pg.evaluate("__said=[]");h0=await pg.inner_html('#body');ops0=(await rec())[0]
    await pg.click('#rt-review');await pg.click('[data-cmd=speak]');await pg.wait_for_timeout(300);await pg.click('[data-cmd=hush]');await pg.wait_for_timeout(900)
    print('6 page and writing record identical after read and stop (bad if True):',(await pg.inner_html('#body'))!=h0 or (await rec())[0]!=ops0)
    # 7 leaving the page stops reading; speed survives a reload
    await pg.click('[data-cmd=speak]');await pg.evaluate("__said=[]");await pg.click('.wtop [data-go=home]');await pg.wait_for_timeout(200)
    print('7 going home stops reading:',await pg.evaluate("__said.some(x=>x.t==='CANCEL')"))
    await pg.reload();await pg.wait_for_timeout(300);await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(300);await pg.click('#rt-review')
    print('7 speed remembered:',await pg.input_value('#srate'))
    await pg.screenshot(path=OUT+'/read_aloud.png')
    # 8 browser without speech
    pg2=await b.new_page();await pg2.add_init_script("delete window.speechSynthesis;Object.defineProperty(window,'speechSynthesis',{value:undefined})");await pg2.goto('http://localhost:8791/index.html');await pg2.wait_for_timeout(300)
    await pg2.click('[data-go=write][data-i="0"]');await pg2.wait_for_timeout(300);await pg2.click('#rt-review')
    print('8 no speech: note shown:',await pg2.evaluate("document.querySelector('#rp-review, .rpanes').innerText.includes('cannot read aloud')"),'| no button:',await pg2.evaluate("!document.querySelector('[data-cmd=speak]')"))
    print('ERR' if errs else 'errors:',errs);await b.close()
asyncio.run(main())
