import os
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
  b=p.chromium.launch(executable_path=os.environ.get('CHROME') or None);c=b.new_context(viewport={'width':390,'height':780},locale='pt-BR');c.add_init_script("try{sessionStorage.setItem('jb.cov','1');localStorage.setItem('jb.inst','1');localStorage.setItem('jb.onb','1');localStorage.getItem('jb.how')||localStorage.setItem('jb.how','c')}catch(e){}")
  pg=c.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.goto(os.environ.get('JB_BASE','http://localhost:8765/'));pg.wait_for_timeout(300)
  for t in ('Asa Branca','Garota de Ipanema','Noite de Viola'):
    pg.click('#bNew'); pg.click('#moreA'); pg.click('#sheet button[data-a=manual]');pg.fill('#fT',t);pg.fill('#fX','G  C\nLinha um aqui\nD  G\nLinha dois aqui');pg.click('#fSave');pg.wait_for_timeout(250);pg.go_back();pg.wait_for_timeout(250)
  pg.click('#slNew');pg.fill('#nsName','Show sábado');pg.keyboard.press('Enter');pg.wait_for_timeout(300)
  print('picker after create:',pg.is_visible('#picker'))
  for t in ('Garota de Ipanema','Asa Branca','Noite de Viola'):pg.locator('#pkList label',has_text=t).click()
  pg.click('#pkDone');pg.wait_for_timeout(200)
  order=lambda:[x.split('. ',1)[1] for x in pg.locator('#list .it button[data-id] b').all_inner_texts()]
  print('order:',order())
  pg.screenshot(path='/tmp/sl_list.png')
  def drag(n,dy):
    bb=pg.locator('#list li.it').nth(n).bounding_box();x=bb['x']+60;y=bb['y']+bb['height']/2
    pg.mouse.move(x,y);pg.mouse.down();pg.wait_for_timeout(450)
    for k in range(1,11):pg.mouse.move(x,y+dy*k/10);pg.wait_for_timeout(16)
    pg.mouse.up();pg.wait_for_timeout(400)
  drag(0,95);print('after dragging 1st down one slot:',order())
  drag(2,-180);print('after dragging 3rd to top:',order())
  print('no arrow buttons:',pg.locator('#list [data-mv]').count()==0);pg.wait_for_timeout(700)
  pg.locator('#list .it button[data-id]').first.click();pg.wait_for_timeout(500)
  print('nav:',pg.inner_text('#slnav').replace('\n',' | '),'| prev disabled:',pg.locator('#pPrev').is_disabled())
  print('end button:',pg.inner_text('#nextEnd').replace('\n',' | '))
  pg.screenshot(path='/tmp/sl_play.png')
  pg.click('#nextEnd');pg.wait_for_timeout(400);print('now:',pg.inner_text('#pT'),'| prev visible:',pg.is_visible('#pPrev'),'| sub:',pg.inner_text('#pA'))
  pg.click('#pNext');pg.wait_for_timeout(400);print('now:',pg.inner_text('#pT'),'| next visible:',pg.is_visible('#pNext'),'| end btn:',pg.locator('#nextEnd').count())
  pg.click('#pPrev');pg.wait_for_timeout(400);print('back to:',pg.inner_text('#pT'))
  # from 'Todas' no setlist nav
  pg.go_back();pg.wait_for_timeout(300);pg.click('.chip[data-vl=all]');pg.locator('#list .it button[data-id]').first.click();pg.wait_for_timeout(400);print('from Todas -> next visible:',pg.is_visible('#pNext'),'end btn:',pg.locator('#nextEnd').count())
  pg.go_back();pg.wait_for_timeout(300);print('ord buttons in Todas:',pg.locator('#list [data-mv]').count())
  print(errs)
