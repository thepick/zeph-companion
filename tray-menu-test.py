from pathlib import Path
exec(Path("notification-test.py").read_text(encoding="utf8").split('def exercise')[0])
def menu_state(hidden,notice):
 w.PostMessage(h,0x8002,1,0x7b)
 try:
  popup=wait(lambda:forproc(p.pid,'#32768'),5)
  menu=w.SendMessage(popup,0x1e1,0,0)
  assert menu
  names={}
  u=ctypes.windll.user32
  for i in range(u.GetMenuItemCount(menu)):
   label=ctypes.create_unicode_buffer(128)
   if u.GetMenuStringW(menu,i,label,len(label),1024):
    names[u.GetMenuItemID(menu,i)]=label.value
  print('Tray',hidden,notice,names,flush=True)
  assert (1 in names)==hidden and (2 in names)!=hidden
  assert (15 in names)==notice and 16 in names and names[18].replace("&","")=="Notification history"
  keys=[n.split('&')[1][0].lower() for n in names.values()]
  assert len(keys)==len(set(keys))
 finally:
  w.PostMessage(h,0x1f,0,0)
  time.sleep(.35)
run('--trial-install')
try:
 p=sp.Popen([app,'--open'])
 h=wait(getwindow)
 wait(lambda:'Sign in' in w.GetWindowText(h),45)
 menu_state(False,False)
 signal(h,2);wait(lambda:not w.IsWindowVisible(h))
 signal(h,79);a=wait(lambda:forproc(p.pid,'ZephCompanionNoticeWindow'))
 menu_state(True,True)
 signal(h,15);wait(lambda:not w.IsWindow(a))
 menu_state(True,False)
 signal(h,16);panel=wait(lambda:forproc(p.pid,'ZephCompanion.Settings'))
 time.sleep(2)
 assert not uia(panel,"""$n=Find-UIItem 'Install in Zen' 'Button'
 $m=Find-UIItem 'Install in Firefox' 'Button'
 $n.Current.Name
 $m.Current.Name""")
 print('PASS tray and deep link')
finally:run('--trial-remove')

