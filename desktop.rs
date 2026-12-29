use super::*;
use std::cell::Cell;
type Proc = unsafe extern "system" fn(usize, u32, usize, isize) -> isize;
extern "system" {
    fn make_window(cls: W, proc: Proc, menu: usize) -> usize;
    fn message_loop();
    fn tray(w: usize, mode: i32, pending: i32, tip: W, note: W) -> i32;
    fn popup(w: usize, menu: usize);
    fn init_view(w: usize, dll: W, data: W, js: W) -> i32;
    fn close_view();
    fn phone_session(message:u32, kind:usize);
    fn size_view();
    fn focus_view();
    fn focus_download();
    fn show_downloads() -> i32;
    fn navigate();
    fn open_inbox();
    fn draft_text(value:W)->i32;
    fn receive_file(sender: usize, payload: isize, output: *mut u16) -> i32;
    fn KillTimer(w: usize, id: usize) -> i32;
    #[cfg(qa)]
    fn simulate();
    #[cfg(qa)]
    fn simulated_inbox();
    #[cfg(qa)]
    fn test_panel(id:i32);
    fn DefWindowProcW(w: usize, m: u32, a: usize, b: isize) -> isize;
    fn DestroyWindow(w: usize) -> i32;
    fn ShowWindow(w: usize, mode: i32) -> i32;
    fn IsWindowVisible(w: usize) -> i32;
    fn IsIconic(w: usize) -> i32;
    fn SetForegroundWindow(w: usize) -> i32;
    fn SetWindowPos(w: usize, after: isize, x: i32, y: i32, cx: i32, cy: i32, flags: u32) -> i32;
    fn GetForegroundWindow() -> usize;
    fn PostQuitMessage(code: i32);
    fn SetWindowTextW(w: usize, s: W) -> i32;
    fn CreatePopupMenu() -> usize;
    fn CreateMenu() -> usize;
    fn DestroyMenu(menu: usize) -> i32;
    fn AppendMenuW(menu: usize, flags: u32, id: usize, s: W) -> i32;
    fn RegisterWindowMessageW(msg: W) -> u32;
    fn SetTimer(w: usize, id: usize, ms: u32, cb: usize) -> usize;
    pub(super) fn init_options(path: W, html: W);
    fn option_enabled(id: i32) -> i32;
    fn show_alert(body: W);
    fn test_alert() -> i32;
    fn dismiss_notice();
    fn notice_overflow() -> i32;
    fn next_notice();
    fn notice_active() -> i32;
    fn open_addon_settings();
    fn connection_status(label: W);
    fn refresh_options();
    fn update_idle(requested:i32)->i32;
    fn open_settings();
    fn history_page(html:W);
    fn open_history();
    fn history_tick();
}
thread_local! {
 static RESTART:Cell<u32>=Cell::new(0);
 static STATE:Cell<&'static str>=Cell::new("Opening Zeph…");
 static VIEW_READY:Cell<bool>=Cell::new(false);
 static TRAY:Cell<bool>=Cell::new(false);
 static FIRST:Cell<bool>=Cell::new(true);
 static OCCUPIED:Cell<bool>=Cell::new(false);
 static SHARE_FROM:Cell<usize>=Cell::new(0);
 static DRAFT:std::cell::RefCell<Option<String>>=std::cell::RefCell::new(None);
 static FILE:std::cell::RefCell<Option<String>>=std::cell::RefCell::new(None);
}
pub const ADD_ZEN: usize = 6;
pub const ADD_FIREFOX: usize = 7;
const PREPARE: u32 = 0x8005;
unsafe fn finish(w: usize, error: &str) {
    transfer::stop();
    KillTimer(w, 3);
    KillTimer(w, 2);
    if FILE.take().is_some() && !error.is_empty() {
        #[cfg(qa)]
        let _ = fs::write(location().with_file_name("trial-share-error.txt"), error);
        #[cfg(not(qa))]
        dialog(error, 48);
    }
}
fn drafting()->bool { DRAFT.with_borrow(|d|d.is_some()) }
unsafe fn end_draft(w:usize,ok:bool){
    if DRAFT.take().is_none(){return}
    KillTimer(w,5);
    if !ok{
        let note="Zeph couldn’t prepare the browser share. Check your sign-in and inbox, then finish or close any open draft before trying again.";
        #[cfg(qa)]
        let _=fs::write(location().with_file_name("qa-text-error.txt"),note);
        #[cfg(not(qa))]
        dialog(note,48);
    }
}
unsafe fn queue(w: usize, s: String) -> isize {
    if drafting() || FILE.with_borrow(|x| x.is_some()) || !valid_batch(&s) {
        return 0;
    }
    FILE.set(Some(s));
    SetTimer(w, 2, 20000, 0);
    post(w, PREPARE);
    1
}
unsafe fn stage(w: usize) {
    if drafting(){
        let value=DRAFT.with_borrow(|d|d.clone()).unwrap_or_default();
        if value.is_empty(){return}
        match STATE.get(){
            "Inbox open" if !OCCUPIED.get()=>{
                DRAFT.set(Some(String::new()));
                if draft_text(wide(&value).as_ptr())==0{end_draft(w,false)}
            }
            "Opening Zeph…"|"Loading…"=>(),
            _=>end_draft(w,false),
        }
        return
    }
    let Some(file) = FILE.with_borrow(|x| x.clone()) else {
        return;
    };
    if file.is_empty() {
        return;
    }
    match STATE.get(){
        "Inbox open"=>{
            FILE.set(Some(String::new()));
            SetTimer(w,2,20000,0);
            transfer::start(file);
            SetTimer(w,3,25,0);
        },
        "Draft or dialog open"=>finish(w,"Finish or close the current draft or dialog, then right-click the file again. Nothing was replaced."),
        "Offline"|"Sign in to receive alerts"=>finish(w,"Connect and sign in to Zeph first. Then right-click the file again."),
        _=>{}
    }
}
unsafe fn item(m: usize, id: usize, s: &str, flags: u32) {
    AppendMenuW(m, flags, id, wide(s).as_ptr());
}
#[no_mangle]
unsafe extern "C" fn save_options(data: *const u8, len: usize) -> i32 {
    if data.is_null() || len > 32768 { return 0; }
    install::save(&location().join("preferences.bin"), std::slice::from_raw_parts(data,len)).is_ok() as i32
}
#[no_mangle]
unsafe extern "C" fn pref_command(id:i32,value:i32)->i32 {
    if value == -1 {
        return match id {
            1=>install::starts(),2=>install::open_at_sign_in(),3=>install::menu_enabled(),_=>false
        } as i32;
    }
    let w=instance();
    let result=(|| -> Res<()> {
        match id {
            1=>install::set_start(value==1)?,
            2=>install::set_open_at_sign_in(value==1)?,
            3=>install::set_menu(value==1,false)?,
            4=>{
                if pending().exists(){fs::remove_file(pending()).map_err(|_| "Could not reset the file count.")?;}
                notify(w,1,None);
            },
            5=>install::set_menu(true,true)?,
            6=>{
                if !install::menu_enabled(){install::set_menu(true,false)?;}
                install::set_start(true)?;
                install::set_open_at_sign_in(false)?;
            },
            7=>install::addon(true)?,
            8=>install::addon(false)?,
            9=>dispatch(w,8)?,
            11=>updates::manual(),
            12=>updates::changed(value==1),
            13=>updates::install_now(idle_for_update(w,true)),
            14=>updates::frequency_changed(),
            10=>{
                if drafting() || OCCUPIED.get() || STATE.get()=="Draft or dialog open" || FILE.with_borrow(|f|f.is_some()){
                    return Err("Finish or close your draft first. Nothing was replaced.".into());
                }
            },
            _=>return Err("Unknown option.".into()),
        }
        Ok(())
    })();
    if let Err(e)=result{dialog(&e,48);return 0}
    1
}
unsafe fn menu(tray: bool, visible: bool) -> usize {
    let m = CreatePopupMenu();
    if visible {
        item(m, 2, "&Hide to tray", 0);
    } else {
        item(m, 1, "&Open Zeph", 0);
    }
    if tray && notice_active()!=0 {
        if notice_overflow()!=0 { item(m, 17, "Show &waiting notification", 0); }
        item(m, 15, "Dismiss all &notifications", 0);
    }
    item(m, 3, "&Reload Zeph", 0);
    item(m, 14, "&Downloads", 0);
    item(m, 18, "Notification h&istory", 0);
    item(m, 10, "Open in &browser…", 0);
    item(m, 0, "", 0x800);
    if tray {
        item(m, 13, "&Settings", 0);
    }
    item(m, 5, "&Test notification", 0);
    item(m, 0, "", 0x800);
    item(m, 16, "Optional Firefox / Zen &add-on…", 0);
    item(m, 8, "He&lp", 0);
    item(m, 0, "", 0x800);
    item(m, 9, "E&xit Zeph", 0);
    m
}
unsafe fn notify(w: usize, mode: i32, note: Option<&str>) -> bool {
    let count = file_count();
    let text = match count {
        0 => STATE.get().to_owned(),
        1 => "1 new file".to_owned(),
        _ => format!("{count} new files"),
    };
    let tip = wide(&format!("Zeph Companion • {text}"));
    let msg = note.map(wide);
    let ok = tray(
        w,
        mode,
        if option_enabled(3)!=0 { count.min(100) as _ } else { 0 },
        tip.as_ptr(),
        null(),
    ) != 0;
    TRAY.set(ok && mode != 2);
    if let Some(body)=msg {show_alert(body.as_ptr());}
    ok
}
unsafe fn title(w: usize, text: &'static str) {
    STATE.set(text);
    connection_status(wide(text).as_ptr());
    let s = if text == "Zeph open" {
        "Zeph Companion".to_string()
    } else {
        format!("Zeph Companion — {text}")
    };
    SetWindowTextW(w, wide(&s).as_ptr());
    notify(w, 1, None);
}
unsafe fn read(w: usize) {
    if STATE.get() == "Inbox open"
        && !OCCUPIED.get() && !drafting() && FILE.with_borrow(Option::is_none)
        && pending().exists()
        && IsWindowVisible(w) != 0
        && IsIconic(w) == 0
        && GetForegroundWindow() == w
    {
        let _ = fs::remove_file(pending());
        notify(w, 1, None);
    }
}
unsafe fn show(w: usize) {
    ShowWindow(w, if IsIconic(w) != 0 { 9 } else { 5 });
    SetForegroundWindow(w);
    focus_view();
    focus_download();
    read(w)
}
unsafe fn show_selection(w: usize) {
    if option_enabled(2)==0 {
        if IsWindowVisible(w)==0 { ShowWindow(w,4); }
        return;
    }
    activate(w);
}
unsafe fn activate(w: usize) {
    // Explorer may still own its popup when the COM selection reaches us.
    SHARE_FROM.set(GetForegroundWindow());
    show(w);
    SetTimer(w, 4, 180, 0);
}
unsafe fn finish_activation(w: usize) {
    KillTimer(w, 4);
    let source = SHARE_FROM.replace(0);
    if source == 0 || source == w || GetForegroundWindow() != source
        || IsWindowVisible(w) == 0 || IsIconic(w) != 0 { return; }
    // Windows can deny keyboard focus. Raise just this window once without pinning it.
    if SetForegroundWindow(w) == 0 && GetForegroundWindow() == source {
        const FLAGS: u32 = 0x0013; // NOMOVE | NOSIZE | NOACTIVATE
        SetWindowPos(w, -1, 0, 0, 0, 0, FLAGS);
        SetWindowPos(w, -2, 0, 0, 0, 0, FLAGS);
    }
}
unsafe fn hide(w: usize) {
    KillTimer(w, 4);
    SHARE_FROM.set(0);
    if !TRAY.get() && !notify(w, 0, None) {
        ShowWindow(w, 9);
        dialog(
            "The tray icon is unavailable. Use Zeph > Exit Zeph to close the app.",
            48,
        );
        return;
    }
    ShowWindow(w, 0);
    if FIRST.replace(false) {
        notify(
            w,
            1,
            Some("Zeph is still running. Click the tray icon to reopen it."),
        );
    }
}
unsafe fn fail(w: usize, code: i32) {
    VIEW_READY.set(false);
    #[cfg(qa)]
    {
        let _ = fs::write(
            location().with_file_name("trial-error.txt"),
            format!("WebView2 {code:08X}"),
        );
    }
    #[cfg(not(qa))]
    {
        if dialog(&format!("Windows couldn’t open WebView2 (0x{code:08X}). Restart the app or install Microsoft’s Evergreen WebView2 Runtime.\n\nOpen the official Microsoft download page?"),0x24)==6{open("https://developer.microsoft.com/microsoft-edge/webview2/#download")}
    }
    shutdown(w);
}
unsafe fn shutdown(w: usize) -> i32 {
    // Close the stack in one batch. Window teardown must not promote queued popups.
    dismiss_notice();
    DestroyWindow(w)
}
unsafe fn dispatch(w: usize, id: usize) -> Res<()> {
    match id{
  1=>show(w),2=>hide(w),3=>{if pref_command(10,0)!=0 {navigate()}},
  4|11|12=>{
      if id==4 {install::set_start(!install::starts())?;}
      else {install::set_open_at_sign_in(id==11)?;}
      refresh_options();
  },
  5=>{if test_alert()==0{return Err("Windows could not show this notification.".into())}},
  13=>open_settings(),
  18=>open_history(),
  15=>dismiss_notice(),
  17=>next_notice(),
  16=>open_addon_settings(),
  14=>{show(w);if show_downloads()==0{return Err("Could not open Downloads. Try again once Zeph has loaded.".into())}},
  ADD_ZEN|ADD_FIREFOX=>{install::addon(id==ADD_ZEN)?;},
  8=>{if dialog("Minimize Zeph to keep it in the system tray. Settings controls what happens when you close it. Click the icon near the clock to reopen it. The tray count shows new files since you last viewed the inbox. Keep Zeph in English for alerts.\n\nOptional Firefox / Zen add-on\nRight-click a link, image address or selected text to open a desktop draft. Review it and press Send yourself. Pin the toolbar icon to see new file counts. Sign in only in the desktop app. No browser tab or additional Zeph device is needed.\n\nNo installation prompt? Use Ctrl+Shift+A > gear > Install Add-on From File. Open the add-on folder now?",0x124)==6{open(&path(&location()))}},
  9=>{shutdown(w);},
  10=>{if dialog("Open Zeph in your default browser? This is a separate session. Signing in there won’t connect the desktop app or enable tray alerts.",0x24)==6{open("https://app.zeph.to/")}},
  #[cfg(qa)] 71=>simulate(),
  #[cfg(qa)] 73=>simulated_inbox(),
  #[cfg(qa)] 74..=129=>test_panel(id as i32),

  _=>{}
 }
    Ok(())
}
thread_local! {
    static LAST_RECEIPT: std::cell::Cell<Option<std::time::Instant>> = const { std::cell::Cell::new(None) };
}
unsafe fn idle_for_update(w:usize,requested:bool)->bool {
    // Allow the inbox script time to locate a new card and begin a download.
    if LAST_RECEIPT.get().is_some_and(|t|t.elapsed()<Duration::from_secs(30)){return false}
    VIEW_READY.get() && (requested || (TRAY.get() && IsWindowVisible(w)==0 && notice_active()==0)) &&
        update_idle(requested as i32)!=0 && !drafting() && !OCCUPIED.get() && STATE.get()!="Draft or dialog open" &&
        FILE.with_borrow(Option::is_none)
}
unsafe extern "system" fn proc(w: usize, m: u32, a: usize, b: isize) -> isize {
    if m != 0 && RESTART.get() == m {
        notify(w, 0, None);
        return 0;
    }
    match m {
        #[cfg(qa)]
        0x8060 => return idle_for_update(w,false) as isize,
        0x4a=>{
            let mut buf=vec![0u16;CAP];
            let n=receive_file(a,b,buf.as_mut_ptr());
            if n<0 {
                if n < -32768 || drafting() || FILE.with_borrow(|v|v.is_some()){return 0}
                let Ok(value)=String::from_utf16(&buf[..(-n) as usize]) else{return 0};
                if value.len()>32768||value.trim().is_empty()||value.contains('\0'){return 0}
                DRAFT.set(Some(value));
                SetTimer(w,5,16000,0);
                post(w,PREPARE);
                return 1
            }
            if n==0{return 0}
            return match String::from_utf16(&buf[..n as usize]){Ok(file)=>queue(w,file),Err(_)=>0}
        },
        PREPARE=>{show_selection(w);stage(w)},
        0x8001 => match a {
            1 => {
                // The first trusted navigation follows WebView2 initialization
                // and registration of the inbox script. No login is required.
                VIEW_READY.set(true);
                OCCUPIED.set(false);
                title(w, "Loading…");
            }
            2 => {
                title(w, "Inbox open");
                read(w);
                stage(w)
            }
            3 | 4 => {
                if a == 3 {
                    LAST_RECEIPT.set(Some(std::time::Instant::now()));
                    let n = b.clamp(1,5) as u32;
                    let count = file_count().saturating_add(n);
                    let _ = install::save(&pending(),count.to_string().as_bytes());
                    let note = if count==1 { "1 new file in Zeph".to_owned() }
                               else { format!("{count} new files in Zeph") };
                    notify(w, 1, Some(&note));
                } else {
                    notify(w, 1, Some("New item received. Open Zeph to view it."));
                }
            }
            5 => {title(w, "Offline");stage(w)},
            6 => title(w, "Couldn’t connect. Use Zeph > Reload Zeph"),
            7 => fail(w, b as i32),
            8 => {
                title(w, "Sign in to receive alerts");
                stage(w);
            }
            9 => title(w, "Zeph open"),
            10=>{title(w,"Draft or dialog open");stage(w)},
            15=>{
                // This is still an occupied draft. Do not replace it on another selection.
                STATE.set("Draft or dialog open");
                connection_status(wide("Draft or dialog open").as_ptr());
                let caption=if b==1 {"Zeph Companion — File attached and ready to send"}
                            else {"Zeph Companion — Files attached and ready to send"};
                SetWindowTextW(w,wide(caption).as_ptr());
                notify(w,1,None);
                stage(w)
            }
            14=>transfer::next(),
            16=>{notify(w,1,None);},
            17=>OCCUPIED.set(b!=0),
            18=>{if drafting(){
                end_draft(w,true);
                SetWindowTextW(w,wide("Zeph Companion — Browser draft ready for review").as_ptr());
            }},
            19=>end_draft(w,false),
            11=>{#[cfg(qa)]let _=fs::write(location().with_file_name("trial-staged.txt"),"yes");finish(w,"")},
            #[cfg(qa)] 71=>{let _=fs::write(location().with_file_name("trial-drop.txt"),"5");},
            12=>finish(w,"Return to the inbox and close any open draft before trying again."),
            13=>finish(w,"Zeph couldn’t confirm all attachments. Check the draft and your file size limit before sending."),
            _ => {}
        },
        0x8002 => match b {
            0x202 | 0x405 | 0x400 | 0x401 => show(w),
            0x205 | 0x7b => {
                let m = menu(true,IsWindowVisible(w)!=0 && IsIconic(w)==0);
                popup(w, m);
                DestroyMenu(m);
            }
            _ => {}
        },
        OPEN if a==1 => {
            activate(w);
            if STATE.get()=="Zeph open" && !OCCUPIED.get() && !drafting() && FILE.with_borrow(Option::is_none) {
                open_inbox();
            }
            return (IsWindowVisible(w)!=0 && IsIconic(w)==0) as isize
        },
        OPEN => show(w),
        SETUP_STATUS => return match (VIEW_READY.get(), IsWindowVisible(w) != 0, TRAY.get()) {
            (true, true, _) => 4,
            (true, false, true) => 5,
            _ => 0,
        },
        AUTO_QUIT => {
            let Some(requested)=updates::requested_by(a) else{return 0};
            if !idle_for_update(w,requested){return 0}
            return shutdown(w) as isize
        }
        QUIT => {
            shutdown(w);
        }
        0x111 => {
            if let Err(e) = dispatch(w, a & 65535) {
                dialog(&e, 48);
            }
        }
        0x10 => if option_enabled(1)!=0 {hide(w)} else {shutdown(w);},
        0x1a => refresh_options(),
        0x2b1 | 0x218 => { // WM_WTSSESSION_CHANGE / WM_POWERBROADCAST
            phone_session(m,a);
            return DefWindowProcW(w,m,a,b)
        },
        0x05 => {
            if a == 1 {
                hide(w)
            } else {
                size_view()
            }
        }
        0x03 => size_view(),
        0x07 => {
            read(w);
            focus_view()
        }
        0x113 if a==6=>{history_tick();updates::tick(idle_for_update(w,false),idle_for_update(w,true))},
        0x113 if a==5=>end_draft(w,false),
        0x113 if a==4=>finish_activation(w),
        0x113 if a==3=>match transfer::poll(){
            Ok(true)=>{SetTimer(w,2,20000,0);},
            Ok(false)=>{},
            Err(e)=>finish(w,&e)
        },
        0x113 if a==2=>finish(w,"Zeph couldn’t confirm the attachment. Check your inbox and draft before trying again."),
        0x113 => {
            if !TRAY.get() && !notify(w, 0, None) && IsWindowVisible(w) == 0 {
                show(w)
            }
            if STATE.get().starts_with("Couldn’t") {
                navigate()
            }
            read(w)
        }
        2 => {
            transfer::stop();
            close_view();
            notify(w, 2, None);
            PostQuitMessage(0);
        }
        _ => return DefWindowProcW(w, m, a, b),
    }
    0
}
pub fn run(quiet: bool, selected: Option<String>) -> Res<()> {
    unsafe {
        init_options(wide(&path(&location().join("preferences.bin"))).as_ptr(),
                     wide(include_str!("settings.html")).as_ptr());
        history_page(wide(include_str!("notification-history.html")).as_ptr());
        updates::initialize();
        RESTART.set(RegisterWindowMessageW(wide("TaskbarCreated").as_ptr()));
        let bar = CreateMenu();
        item(bar, menu(false,true), "&Zeph", 16);
        item(bar, 13, "&Settings", 0);
        let w = make_window(wide(CLASS).as_ptr(), proc, bar);
        if w == 0 {
            return Err("Windows couldn’t create the Zeph window.".into());
        }
        let tray_ok = notify(w, 0, None);
        if (!quiet && (selected.is_none() || option_enabled(2)!=0)) || !tray_ok {
            show(w)
        }
        SetTimer(w, 1, 15000, 0);
        SetTimer(w,6,2000,0);
        if let Some(file) = selected {
            queue(w, file);
        }
        let hr = init_view(
            w,
            wide(&path(&location().join("WebView2Loader.dll"))).as_ptr(),
            wide(&path(&location().join("Profile"))).as_ptr(),
            wide(include_str!("watch.js")).as_ptr(),
        );
        if hr < 0 {
            fail(w, hr)
        } else {
            message_loop()
        }
    }
    Ok(())
}
