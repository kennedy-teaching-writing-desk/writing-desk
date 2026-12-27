import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
# Links that open one assignment: built-in class, class link + assignment, unknown assignment, switching between saved classes
import asyncio
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();errs=[]
    def watch(pg):pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    # A: the page's own class (no class link): short link
    ctx=await b.new_context(permissions=['clipboard-read','clipboard-write']);pg=await ctx.new_page();watch(pg)
    await pg.goto('http://localhost:8791/index.html');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(300)
    await pg.click('[data-go=setup]');await pg.wait_for_timeout(300);await pg.click('#stt-asg')
    if not await pg.is_visible('[data-go=alink][data-i="0"]'):await pg.click('#as0')
    await pg.click('[data-go=alink][data-i="0"]');await pg.wait_for_timeout(300)
    link=await pg.input_value('#al0');print('A link:',link,'| note:',await pg.inner_text('#als0'))
    print('A short link for the page class:','#a=' in link and '#class=' not in link)
    clip=await pg.evaluate("navigator.clipboard.readText()");print('A copied to clipboard:',clip==link)
    ctx2=await b.new_context();pg2=await ctx2.new_page();watch(pg2);await pg2.goto(link);await pg2.wait_for_timeout(700)
    print('A opens the assignment:',await pg2.evaluate("!!document.getElementById('body')"),'| title:',await pg2.inner_text('.wtop'),'| address cleaned:',await pg2.evaluate("location.hash===''"))
    await ctx2.close()
    # B: unknown assignment
    ctx3=await b.new_context();pg3=await ctx3.new_page();watch(pg3);await pg3.goto('http://localhost:8791/index.html#a=nope123');await pg3.wait_for_timeout(600)
    print('B unknown: stays home:',await pg3.evaluate("!document.getElementById('body')"),'| message:',await pg3.inner_text('#status'));await ctx3.close()
    # C: a class made in setup: class link + assignment
    await pg.goto('http://localhost:8790/index.html');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(300)
    await pg.click('[data-go=setup]');await pg.wait_for_timeout(300)
    await pg.click('#stt-asg')
    await pg.click('[data-go=aadd]');await pg.fill('input[data-a="0"][data-f=title]','Response 1');await pg.wait_for_timeout(100)
    await pg.click('[data-go=aadd]');await pg.fill('input[data-a="1"][data-f=title]','Response 2');await pg.wait_for_timeout(100)
    await pg.click('[data-go=alink][data-i="1"]');await pg.wait_for_timeout(300)
    nolink=await pg.inner_text('#als1');print('C before a class link:',nolink)
    await pg.click('#stt-shr');await pg.click('[data-go=mklink]');await pg.wait_for_timeout(500)
    await pg.click('#stt-asg')
    if not await pg.is_visible('[data-go=alink][data-i="1"]'):await pg.click('#as1')
    await pg.click('[data-go=alink][data-i="1"]');await pg.wait_for_timeout(400)
    link2=await pg.input_value('#al1');print('C class link with assignment:','#class=' in link2 and '&a=' in link2)
    ctx4=await b.new_context();pg4=await ctx4.new_page();watch(pg4);await pg4.goto(link2);await pg4.wait_for_timeout(800)
    print('C student lands on Response 2:',await pg4.evaluate("!!document.getElementById('body')"),'|',(await pg4.inner_text('.wtop'))[:60])
    print('C student cannot open setup (class locked):',await pg4.evaluate("(()=>{try{return !!JSON.parse(localStorage.getItem('desk-global-classes'))&&Object.values(JSON.parse(localStorage.getItem('desk-global-classes'))).every(c=>!c.adm)}catch(e){return 'err'}})()"))
    # D: student with two classes saved; a short link for the other class switches to it
    await pg4.click('.wtop [data-go=home]');await pg4.wait_for_timeout(300)
    k_other=link2.split('&a=')[1]
    await pg4.evaluate("(()=>{const cl=JSON.parse(localStorage.getItem('desk-global-classes'));cl['zz9']={id:'zz9',course:'Other Course',instructor:'X',key:'k2',assignments:[{id:'q1',title:'Other essay'}]};localStorage.setItem('desk-global-classes',JSON.stringify(cl));localStorage.setItem('desk-global-current',JSON.stringify('zz9'))})()")
    await pg4.goto('http://localhost:8790/index.html');await pg4.wait_for_timeout(500);print('D now in:',(await pg4.inner_text('main'))[:40].replace('\n',' '))
    await pg4.goto('http://localhost:8790/index.html#a='+k_other);await pg4.wait_for_timeout(1200)
    print('D switched class and opened:',await pg4.evaluate("!!document.getElementById('body')"),'|',(await pg4.inner_text('.wtop'))[:60])
    await ctx4.close()
    print('ERR' if errs else 'errors:',errs);await b.close()
asyncio.run(main())
