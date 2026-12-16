import os
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
  b=p.chromium.launch(executable_path=os.environ.get('CHROME') or None);c=b.new_context(viewport={'width':390,'height':780},locale='pt-BR');c.add_init_script("try{localStorage.setItem('jb.inst','1');localStorage.setItem('jb.onb','1')}catch(e){}")
  pg=c.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.goto(os.environ.get('JB_BASE','http://localhost:8765/'));pg.wait_for_timeout(300)
  for t in ('Asa Branca','Garota de Ipanema','Noite de Viola'):
    pg.click('#bNew'); pg.click('#sheet button[data-a=other]');pg.click('#sheet button[data-a=manual]');pg.fill('#fT',t);pg.fill('#fX','G  C\nLinha um aqui\nD  G\nLinha dois aqui');pg.click('#fSave');pg.wait_for_timeout(250);pg.go_back();pg.wait_for_timeout(250)
  pg.click('#slNew');pg.fill('#nsName','Show sábado');pg.keyboard.press('Enter');pg.wait_for_timeout(300)
  print('picker after create:',pg.is_visible('#picker'))
  for t in ('Garota de Ipanema','Asa Branca','Noite de Viola'):pg.locator('#pkList label',has_text=t).click()
  pg.click('#pkDone');pg.wait_for_timeout(200)
  order=lambda:[x.split('. ',1)[1] for x in pg.locator('#list .it button[data-id] b').all_inner_texts()]
  print('order:',order())
  pg.screenshot(path='/tmp/sl_list.png')
  pg.click('#list [data-mv=dn][data-sid]>>nth=0');pg.wait_for_timeout(200);print('after ▼ on 1st:',order())
  pg.click('#list [data-mv=up]>>nth=2');pg.wait_for_timeout(200);print('after ▲ on 3rd:',order())
  print('first ▲ disabled:',pg.locator('#list [data-mv=up]').first.is_disabled(),'last ▼ disabled:',pg.locator('#list [data-mv=dn]').last.is_disabled())
  pg.locator('#list .it button[data-id]').first.click();pg.wait_for_timeout(500)
  print('nav:',pg.inner_text('#slnav').replace('\n',' | '),'| prev disabled:',pg.locator('#pPrev').is_disabled())
  print('end button:',pg.inner_text('#nextEnd').replace('\n',' | '))
  pg.screenshot(path='/tmp/sl_play.png')
  pg.click('#nextEnd');pg.wait_for_timeout(400);print('now:',pg.inner_text('#pT'),'| prev visible:',pg.is_visible('#pPrev'),'| sub:',pg.inner_text('#pA'))
  pg.click('#pNext');pg.wait_for_timeout(400);print('now:',pg.inner_text('#pT'),'| next visible:',pg.is_visible('#pNext'),'| end btn:',pg.locator('#nextEnd').count())
  pg.click('#pPrev');pg.wait_for_timeout(400);print('back to:',pg.inner_text('#pT'))
  # from 'Todas' no setlist nav
  pg.go_back();pg.wait_for_timeout(300);pg.click('.chip[data-vl=all]');pg.locator('#list .it button[data-id]').first.click();pg.wait_for_timeout(400);print('from Todas -> next visible:',pg.is_visible('#pNext'),'end btn:',pg.locator('#nextEnd').count())
  pg.go_back();pg.wait_for_timeout(300);print('ord buttons in Todas:',pg.locator('#list .ord').count())
  print(errs)
