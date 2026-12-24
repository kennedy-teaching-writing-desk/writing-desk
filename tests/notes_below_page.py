import os,sys
HERE=os.environ.get('WD_TESTS') or os.path.dirname(os.path.abspath(globals().get('__file__','.')));OUT=os.environ.get('WD_OUT',os.path.join(HERE,'out'));os.makedirs(OUT,exist_ok=True)
# Footnotes and endnotes show as numbers in the text and are typed in a list below the page.
# Their text stays in the page for the writing record, the replay and the PDF.
import asyncio,subprocess,re
from playwright.async_api import async_playwright
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();ctx=await b.new_context(accept_downloads=True,viewport={'width':1366,'height':900});pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)[:200]))
    await pg.goto('http://localhost:8791/index.html');await pg.evaluate("localStorage.clear()");await pg.reload();await pg.wait_for_timeout(400)
    await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(300);await pg.fill('#name','Pat Doe')
    await pg.click('#body');await pg.keyboard.type('A first claim')
    await pg.click('#rt-insert');await pg.click('[data-cmd=fn]');await pg.wait_for_timeout(200)
    print('A focus moves to the note list:',await pg.evaluate("document.activeElement.classList.contains('fned')"),'| label:',await pg.evaluate("document.activeElement.getAttribute('aria-label')"))
    await pg.keyboard.type('Smith, Book Title, 2001.');await pg.keyboard.press('Enter');await pg.wait_for_timeout(150)
    print('A Enter returns to the text:',await pg.evaluate("document.activeElement.id"))
    await pg.keyboard.type('and the claim goes on.');await pg.wait_for_timeout(200)
    vis=await pg.evaluate("(()=>{const b=document.getElementById('body');const sp=b.querySelector('.fn');return [getComputedStyle(sp).fontSize, Math.round(sp.getBoundingClientRect().width)]})()")
    print('B note text hidden in the running text (font size, width px):',vis)
    print('B page text still holds the note (bad if False):','Smith, Book Title' in await pg.evaluate("document.getElementById('body').innerText"))
    print('B list shows:',await pg.evaluate("[...document.querySelectorAll('#fnarea .fnrow')].map(r=>r.innerText.replace(/\\u200B/g,'').replace(/\\n/g,' '))"),'| heading:',await pg.inner_text('#fnh'))
    print('B text after note:',repr(await pg.evaluate("document.getElementById('body').innerText.replace(/\\u200B/g,'')")))
    # second note before the first: numbering
    await pg.keyboard.press('Control+Home');await pg.keyboard.press('End') if False else None
    await pg.evaluate("(()=>{const b=document.getElementById('body');const w=document.createTreeWalker(b,4);const n=w.nextNode();const r=document.createRange();r.setStart(n,1);r.collapse(true);getSelection().removeAllRanges();getSelection().addRange(r);b.focus()})()")
    await pg.click('[data-cmd=fn]');await pg.wait_for_timeout(200);await pg.keyboard.type('Earlier note.');await pg.keyboard.press('Enter');await pg.wait_for_timeout(200)
    print('C order follows the text:',await pg.evaluate("[...document.querySelectorAll('#fnarea .fned')].map(e=>e.textContent.replace(/\\u200B/g,''))"))
    # click a number in the text opens its note
    await pg.evaluate("document.querySelectorAll('#body .fn')[1].click()");await pg.wait_for_timeout(100)
    print('D clicking a number opens that note:',await pg.evaluate("document.activeElement.dataset.fi"),'| marked in text:',await pg.evaluate("document.querySelectorAll('#body .fn')[1].classList.contains('fncur')"))
    # italics in a note
    await pg.keyboard.type(' Also');await pg.keyboard.press('Shift+Home');await pg.keyboard.press('Control+i');await pg.wait_for_timeout(150);await pg.keyboard.press('End')
    print('D italic in note reaches the page:',await pg.evaluate("!!document.querySelectorAll('#body .fn')[1].querySelector('i')"))
    await pg.keyboard.press('Enter')
    # paste from outside into a note is refused
    await pg.evaluate("document.querySelectorAll('#body .fn')[0].click()")
    await pg.evaluate("(()=>{const ed=document.activeElement;const dt=new DataTransfer();dt.setData('text/plain','PASTED FROM ELSEWHERE');ed.dispatchEvent(new ClipboardEvent('paste',{clipboardData:dt,bubbles:true,cancelable:true}))})()")
    # script writing into a note is reverted
    await pg.wait_for_timeout(300)
    await pg.evaluate("(()=>{document.querySelector('#fnarea .fned').textContent='SCRIPTED TEXT'})()");await pg.wait_for_timeout(200)
    t=await pg.evaluate("document.getElementById('body').innerText")
    print('E paste and script kept out (bad if True):','PASTED' in t or 'SCRIPTED' in t,'| editor not reverted (bad if True):',not await pg.evaluate("!document.querySelector('#fnarea').innerText.includes('SCRIPTED')"))
    await pg.keyboard.press('Escape');await pg.wait_for_timeout(300)
    # empty note + Backspace removes it
    await pg.click('[data-cmd=fn]');await pg.wait_for_timeout(200);n0=await pg.evaluate("document.querySelectorAll('#body .fn').length");await pg.keyboard.press('Backspace');await pg.wait_for_timeout(200)
    print('F empty note removed with Backspace:',n0,'->',await pg.evaluate("document.querySelectorAll('#body .fn').length"),'| back in text:',await pg.evaluate("document.activeElement.id"))
    # endnotes heading
    await pg.click('#rt-layout');await pg.select_option('#lnt','e');await pg.wait_for_timeout(200);print('G endnotes heading:',await pg.inner_text('#fnh'))
    await pg.select_option('#lnt','f');await pg.wait_for_timeout(200)
    # survives a reload; saved draft has no editing attribute
    await pg.wait_for_timeout(1000);html=await pg.evaluate("(()=>{const k=Object.keys(localStorage).find(k=>/^desk-\\d+-d-/.test(k));return JSON.parse(localStorage.getItem(k)).html})()")
    print('H saved draft clean (bad if True):','contenteditable' in html)
    await pg.reload();await pg.wait_for_timeout(300);await pg.click('[data-go=write][data-i="0"]');await pg.wait_for_timeout(300)
    print('H after reload:',await pg.evaluate("[...document.querySelectorAll('#fnarea .fned')].map(e=>e.textContent.replace(/\\u200B/g,''))"))
    await pg.screenshot(path=OUT+'/notes_below.png')
    # PDF: notes at the foot of the page; record and replay check out
    async with pg.expect_download() as dl: await pg.click('.toolbar [data-go=pdf]')
    d=await dl.value;f=OUT+'/notes_below.pdf';await d.save_as(f);txt=subprocess.run(['pdftotext','-layout',f,'-'],capture_output=True,text=True).stdout
    print('I PDF has both notes:','Earlier note' in txt and 'Smith, Book Title' in txt)
    await pg.click('.wtop [data-go=home]');await pg.click('[data-go=setup]');await pg.wait_for_timeout(300);await pg.click('#stt-chk');await pg.set_input_files('#bcfile',[f]);await pg.wait_for_timeout(1500)
    print('I checker:',await pg.evaluate("[...document.querySelectorAll('.bct tbody tr')].map(r=>[...r.cells].slice(3,5).map(c=>c.innerText).join(' | '))"))
    print('ERR' if errs else 'errors:',errs);await b.close()
asyncio.run(main())
