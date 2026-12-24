import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
import asyncio,json,base64
g={};exec(open(os.path.join(HERE,'multi_class.py')).read().split('async def main()')[0],g)
ORIG=g['ORIG'];STORE=g['STORE']
async def main():
  from playwright.async_api import async_playwright
  async with async_playwright() as p:
    b=await p.chromium.launch();errs=[]
    cfg={'course':'ENG 101','key':'k1','id':'cls9','assignments':[{'id':'a1','title':'Real'}]}
    link=ORIG+'#class='+base64.urlsafe_b64encode(json.dumps(cfg).encode()).decode().rstrip('=')
    STORE['classes/cls9.json']={'sha':'s','content':json.dumps({'app':'writing-desk-assignments','id':'cls9','course':'<img src=x onerror=window.__r=1>','key':'STOLEN','adm':'x','pin':{'h':'1'},'__proto__':{'polluted':1},'pdfFont':'<b>','assignments':[{'id':'a1','title':'Real','link':'javascript:window.__r=2','prompt':'x'*20000,'dd':'2027-13-45','dt':'99:99','tz':'Evil/<script>','hide':'yes'},{'__proto__':{'p':1},'title':'B','lk':'drop table'}]+[{'title':'n%d'%i} for i in range(400)]})}
    c=await g['ctxf'](b);pg=await c.new_page();pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.goto(link);await pg.wait_for_timeout(900)
    st=await pg.evaluate("JSON.parse(localStorage.getItem('desk-global-classes')).cls9")
    a0=st['assignments'][0]
    print('key/adm/pin taken from file (bad if any):',st['key']!='k1','adm' in st,('pin' in st))
    print('cards:',await pg.evaluate("document.querySelectorAll('.card').length"),'| capped at 200:',len(st['assignments'])==200,'| prompt capped:',len(a0['prompt'])==8000)
    print('bad dd/dt/tz/hide dropped:',[k in a0 for k in ['dd','dt','tz']],a0.get('hide'),'| bad lk dropped:','lk' not in st['assignments'][1] or st['assignments'][1]['lk']!='drop table')
    print('javascript link rendered:',await pg.evaluate("[...document.querySelectorAll('a')].some(a=>(a.getAttribute('href')||'').startsWith('javascript'))"),'| xss:',await pg.evaluate("window.__r"),'| prototype polluted:',await pg.evaluate("({}).polluted!==undefined||({}).p!==undefined"),'| font:',st.get('pdfFont'))
    print('ERR',errs[:3]);await b.close()
asyncio.run(main())
