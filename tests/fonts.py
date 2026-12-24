import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
import asyncio
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(accept_downloads=True);pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.goto('http://localhost:8791/index.html');await pg.wait_for_timeout(400);await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(300)
    await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(300);await pg.fill('#name','Ana Lopez');await pg.fill('#inst','Dr. Kennedy') if await pg.query_selector('#inst') else None
    await pg.click('#body')
    T=pg.keyboard.type
    await T('The corridor kept going after the last door, and the carpet changed colour twice before I noticed that the numbers on the doors had started to repeat. ')
    await pg.keyboard.press('Control+b');await T('Bold words here');await pg.keyboard.press('Control+b');await T(' and ')
    await pg.keyboard.press('Control+i');await T('italic words that should be measured with the italic widths');await pg.keyboard.press('Control+i')
    await T(' then a ridiculously long unbreakablewordthatgoesonandonandonandonandonandonandonandonandonandonandonandonforever to test splitting.')
    await pg.keyboard.press('Enter');await T('A second paragraph with WWWWWWWW and iiiiiiii and MMMM mmm to stress proportional widths.')
    await pg.keyboard.press('Enter');await pg.select_option('#stylesel','q');await T('A block quote long enough to wrap onto a second line so that its indentation can be checked against the margins of the page.')
    await pg.keyboard.press('Enter');await pg.select_option('#stylesel','q');await pg.click('[data-cmd=ol]');await T('first item in a numbered list');await pg.keyboard.press('Enter');await T('second item')
    await pg.wait_for_timeout(300)
    for f in ['times','arial','courier']:
      await pg.click('[data-go=menu]');await pg.wait_for_timeout(150)
      await pg.click(f'#menu input[name=font][value={f}]');await pg.keyboard.press('Escape')
      async with pg.expect_download() as dl: await pg.click('.toolbar [data-go=pdf]')
      d=await dl.value;await d.save_as(OUT+f'/font_{f}.pdf')
    # menu text and instructor override
    await pg.click('[data-go=menu]');m=await pg.inner_text('#menu');print('menu has PDF font:', 'Font for the PDF' in m, '| screen fonts:', await pg.evaluate("[...document.querySelectorAll('#menu input[name=font]')].map(i=>i.value).join(',')"))
    await pg.click('#menu input[name=font][value=dyslexic]');await pg.wait_for_timeout(1500)
    print('dyslexic css loaded:',await pg.evaluate("[...document.querySelectorAll('link[id^=fl-dyslexic]')].length"),'| --font:',await pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--font')"))
    await pg.keyboard.press('Escape')
    await pg.click('[data-go=setup]');await pg.wait_for_timeout(300)
    await pg.click('#stt-set');await pg.wait_for_timeout(150)
    await pg.select_option('#sf select[name=pdfFont]','arial');await pg.evaluate("readSetup&&0") if False else None
    print('setup select present:',await pg.evaluate("!!document.querySelector('#sf select[name=pdfFont]')"))
    await pg.set_input_files('#bcfile',[OUT+'/font_times.pdf',OUT+'/font_arial.pdf',OUT+'/font_courier.pdf']);await pg.wait_for_timeout(1500)
    print('checker:',(await pg.inner_text('#bcres')).replace('\n',' | ').replace('\t',' / ')[:400])
    print('ERR',errs);await b.close()
asyncio.run(main())
