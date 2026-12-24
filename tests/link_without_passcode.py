import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
import asyncio,json,base64
src=open(os.path.join(HERE,'lib_github_mock.py')).read().split('async def main')[0];g={};exec(src,g)
ORIG=g['ORIG']
async def ctxf(b):
    ctx=await b.new_context(service_workers='block',viewport={'width':1280,'height':900},accept_downloads=True)
    await ctx.route(ORIG+'**',g['site']);await ctx.route('https://api.github.com/**',g['api']);return ctx
def dec(link):
    t=link.split('#class=')[1];t+='='*(-len(t)%4);return json.loads(base64.urlsafe_b64decode(t).decode())
async def main():
  from playwright.async_api import async_playwright
  async with async_playwright() as p:
    b=await p.chromium.launch();errs=[]
    ctx=await ctxf(b);pg=await ctx.new_page();pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.goto(ORIG);await pg.wait_for_timeout(400);await pg.click('[data-go=setup]');await pg.wait_for_selector('#sf')
    await pg.add_style_tag(content='.stp[hidden]{display:block!important}')
    await pg.fill('#sf [name=course]','ENG 101')
    await pg.fill('#pin1','correct horse battery');await pg.fill('#pin2','correct horse battery');await pg.click('[data-go=pinset]');await pg.wait_for_timeout(1500)
    await pg.click('[data-go=mklink]');await pg.wait_for_timeout(500);link=await pg.input_value('#cllink')
    d=dec(link);print('link has passcode copy:','pin' in d,'| has check key:','key' in d,'| has adm:','adm' in d)
    async with pg.expect_download() as dl: await pg.click('[data-go=clsave]')
    f=await dl.value;await f.save_as(OUT+'/cls.json');cf=json.load(open(OUT+'/cls.json'));print('class file has passcode:','pin' in cf.get('config',{}))
    # instructor opens own link in same browser: passcode still required
    await pg.goto(ORIG+'?r=1'+link[link.find('#'):]);await pg.wait_for_timeout(800);await pg.click('[data-go=setup]');await pg.wait_for_timeout(600)
    print('own browser after own link -> passcode prompt:',await pg.locator('#pinin').count()>0 or await pg.locator('#sf').count()>0, '| stored pin kept:',await pg.evaluate("Object.values(JSON.parse(localStorage.getItem('desk-global-classes')||'{}')).some(c=>c.pin&&c.pin.h)"))
    # student computer
    c2=await ctxf(b);s=await c2.new_page();s.on('pageerror',lambda e:errs.append('S:'+str(e)[:200]))
    await s.goto(link);await s.wait_for_timeout(800)
    print('student stored pin:',await s.evaluate("Object.values(JSON.parse(localStorage.getItem('desk-global-classes')||'{}')).some(c=>c.pin)"))
    await s.click('[data-go=setup]');await s.wait_for_timeout(500)
    print('student sees unlock-by-file:',await s.locator('#unlockfile').count())
    # instructor on another computer with portable drive file
    await s.set_input_files('#unlockfile',OUT+'/cls.json');await s.wait_for_timeout(800)
    print('setup opened from class file:',await s.locator('#sf').count()>0,'| passcode restored:',await s.evaluate("Object.values(JSON.parse(localStorage.getItem('desk-global-classes')||'{}')).some(c=>c.pin&&c.pin.h)"))
    print('ERR',errs[:4]);await b.close()
asyncio.run(main())
