import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
# Backup reminder, storage protection and "Remove my work from this computer"
import asyncio,json,datetime
from playwright.async_api import async_playwright
WORDS=' '.join(['word%d'%i for i in range(160)])+' '
NSJS="Object.keys(localStorage).filter(k=>/^desk-\\d+-/.test(k))"
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(accept_downloads=True,viewport={'width':1366,'height':800});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.goto('http://localhost:8791/index.html');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(300)
    vis=lambda:pg.evaluate("(e=>!!e&&!e.hidden)(document.querySelector('#bkup'))")
    txt=lambda:pg.evaluate("(e=>e?e.innerText:'')(document.querySelector('#bkup'))")
    await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(300)
    await pg.click('#body');await pg.keyboard.type(WORDS);await pg.wait_for_timeout(900)
    print('A new draft, no reminder (bad if True):',await vis())
    print('A storage protection asked:',await pg.evaluate("localStorage.getItem('desk-global-persist')!==null"))
    key=await pg.evaluate(NSJS+".find(k=>/-d-/.test(k))")
    async def edit(js):
      await pg.click('[data-go=home]');await pg.wait_for_timeout(200)
      await pg.evaluate("(([k,js])=>{const v=JSON.parse(localStorage.getItem(k));(new Function('v',js))(v);localStorage.setItem(k,JSON.stringify(v))})",[key,js])
      await pg.reload();await pg.wait_for_timeout(300);await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(400)
    await edit("v.log.first=Date.now()-4*864e5")
    print('B four days, never saved to a file:',await vis(),'|',(await txt()).split('\n')[0])
    await pg.screenshot(path=OUT+'/reminder.png')
    await pg.click('[data-go=bksnooze]');await pg.wait_for_timeout(200)
    print('C Not now hides it:',not await vis(),'| focus back in page:',await pg.evaluate("document.activeElement.id"))
    await pg.click('[data-go=home]');await pg.reload();await pg.wait_for_timeout(300);await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(400)
    print('C still hidden after reopening (bad if True):',await vis())
    await edit("v.bks=0")
    print('D back after the snooze ends:',await vis())
    async with pg.expect_download() as dl: await pg.click('#bkup [data-go=wip]')
    d=await dl.value;await d.save_as(OUT+'/reminder_wip.json');await pg.wait_for_timeout(300)
    print('D saved to file, reminder gone:',not await vis(),'| file has draft:',bool(json.load(open(OUT+'/reminder_wip.json'))['drafts']))
    await edit("v.wip=Date.now()-5*864e5")
    print('D last file save five days ago:',(await txt()).split('\n')[0])
    await edit("v.wip=Date.now()-1*864e5")
    print('D one day since file save, no reminder (bad if True):',await vis())
    # a short draft never nags
    await pg.click('[data-go=home]');await pg.wait_for_timeout(200)
    # due date close: serve the page with a due date tomorrow
    tom=(datetime.date.today()+datetime.timedelta(days=1)).isoformat()
    async def due(route):
      r=await route.fetch();h=await r.text();h=h.replace('"due": ""','"due": "","dd": "%s","dt": "23:00","tz": "UTC"'%tom,1);await route.fulfill(response=r,body=h)
    await pg.route('**/index.html',due);await pg.reload();await pg.wait_for_timeout(300)
    await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(400)
    print('E due tomorrow, file saved a day ago:',await vis(),'|',(await txt()).split('\n')[0])
    await pg.unroute('**/index.html');await pg.click('[data-go=home]');await pg.reload();await pg.wait_for_timeout(300)
    # Remove my work
    await pg.evaluate("localStorage.setItem('desk-123-d-free',JSON.stringify({title:'Other class',html:'x'}));localStorage.setItem('desk-123-drafts','{}');localStorage.setItem('desk-global-keep','1')")
    await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(300)
    await pg.click('[data-go=menu]');await pg.click('#menu [data-go=clearask]');await pg.wait_for_timeout(200)
    print('F dialog:',await pg.inner_text('#settings h2'),'| other-class box:',await pg.evaluate("!!document.querySelector('#rmall')"),'| focus on Keep:',await pg.evaluate("document.activeElement.value"))
    await pg.click('#settings button[value=no]');await pg.wait_for_timeout(200)
    n0=await pg.evaluate(NSJS+".length");print('F keep everything, keys still there:',n0)
    await pg.click('[data-go=menu]');await pg.click('#menu [data-go=clearask]');await pg.wait_for_timeout(200)
    async with pg.expect_download() as dl: await pg.click('#settings button[value=save]')
    await (await dl.value).save_as(OUT+'/remove_first.json');await pg.wait_for_timeout(300)
    print('G save first, dialog back:',await pg.evaluate("document.querySelector('#settings').open"))
    await pg.click('#settings button[value=yes]');await pg.wait_for_timeout(400)
    left=await pg.evaluate(NSJS);print('H removed this class:',left,'| global kept:',await pg.evaluate("localStorage.getItem('desk-global-keep')==='1'"),'| on home:',await pg.evaluate("!document.querySelector('#body')"))
    await pg.wait_for_timeout(1000);print('H nothing written back after removal (bad if True):',any(not k.startswith('desk-123-') for k in await pg.evaluate(NSJS)))
    await pg.click('[data-go=clearask]');await pg.wait_for_timeout(200);await pg.check('#rmall');await pg.click('#settings button[value=yes]');await pg.wait_for_timeout(300)
    print('I other classes removed too:',await pg.evaluate(NSJS),'| status:',await pg.inner_text('#status'))
    await pg.screenshot(path=OUT+'/remove_done.png')
    print('ERR' if errs else 'errors:',errs);await b.close()
asyncio.run(main())
