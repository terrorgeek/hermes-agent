
"""Live Hermes computer_use probe on Win32 synthetic fixtures (disposable GitHub Windows runner only)."""
import base64, json, os, sys, time, traceback
OUT=os.environ["PROBE_OUT"]; LOG=os.environ["FIXTURE_LOG"]; os.makedirs(OUT,exist_ok=True); results=[]
def lines():
    try: return open(LOG,encoding="utf-8",errors="replace").read().splitlines()
    except OSError: return []
def strip(o,tag,n=[0]):
    if isinstance(o,dict):
        r={}
        for k,v in o.items():
            if isinstance(v,str) and (len(v)>2000 and k in("data","image","screenshot","image_base64","png") or v.startswith("data:image")):
                n[0]+=1; p=f"{OUT}/{tag}-{n[0]}.png"
                try: open(p,"wb").write(base64.b64decode(v.split(",")[-1]))
                except Exception: pass
                r[k]=f"<image -> {p}>"
            else: r[k]=strip(v,tag)
        return r
    if isinstance(o,list): return [strip(x,tag) for x in o]
    if isinstance(o,str) and len(o)>4000: return o[:4000]+"...<trunc>"
    return o
def call(tag,args):
    from tools.computer_use.tool import handle_computer_use
    b=len(lines()); t0=time.monotonic()
    try:
        raw=handle_computer_use(args,session_id="cua9-win",task_id=None); obj=json.loads(raw) if isinstance(raw,str) else raw
    except Exception as e: obj={"exception":repr(e),"tb":traceback.format_exc()[-3000:]}
    dt=round(time.monotonic()-t0,3); time.sleep(0.6)
    s=strip(obj,tag); ev=lines()[b:]
    results.append({"tag":tag,"args":args,"seconds":dt,"new_fixture_events":ev,"result":s})
    print(f"=== {tag} ({dt}s) events={ev}"); print(json.dumps(s,default=str)[:3000]); sys.stdout.flush()
    json.dump(results,open(f"{OUT}/probe.json","w"),indent=1,default=str)
    return obj if isinstance(obj,dict) else {}
def find_el(obj,label):
    hit=[]
    def w(o):
        if isinstance(o,dict):
            if label.lower() in str(o.get("label","")).lower() and "index" in o: hit.append(o)
            for v in o.values(): w(v)
        elif isinstance(o,list):
            for v in o: w(v)
    w(obj); return hit
def bind_js(title): return f"var x=windows.filter(function(z){{return /{title}/.test(z.title||'')}}); emit(x.length); if(x.length) bind(x[0].pid,x[0].window_id)"

def fg():
    import win32gui; return win32gui.GetForegroundWindow()
def raise_external(hwnd):
    """Test harness only: raise a window outside Hermes (simulates the user switching focus)."""
    import win32gui, win32api, win32con
    win32api.keybd_event(win32con.VK_MENU,0,0,0); win32api.keybd_event(win32con.VK_MENU,0,win32con.KEYEVENTF_KEYUP,0)
    try: win32gui.SetForegroundWindow(hwnd)
    except Exception as e: print("SetForegroundWindow error",e)
    time.sleep(0.8)
def guard_section(wins):
    from tools.computer_use import cua_backend
    A=[w for w in wins if w.get("title")=="CUA9 Alpha"][0]; B=[w for w in wins if w.get("title")=="CUA9 Bravo"][0]
    ta={"pid":A["pid"],"window_id":A["window_id"]}; tb={"pid":B["pid"],"window_id":B["window_id"]}
    G={}
    # bind+observe Alpha via notebook (raises it), then direct guard checks on real HWNDs
    call("g_bind_alpha",{"action":"program","code":bind_js("CUA9 Alpha")})
    call("g_shot_alpha",{"action":"program","code":"shot()"})
    be=cua_backend.CuaDriverBackend()
    G["fg_hwnd_is_alpha"]=fg()==ta["window_id"]
    G["direct_alpha_fg_focused_not_blocked"]=be.sequence_blocked(ta,foreground=True)
    G["direct_alpha_bg_not_blocked"]=be.sequence_blocked(ta,foreground=False)
    G["direct_bad_pid_blocked_bg"]=be.sequence_blocked({**ta,"pid":ta["pid"]+1},foreground=False)
    G["direct_bad_pid_blocked_fg"]=be.sequence_blocked({**ta,"pid":tb["pid"]},foreground=True)
    G["direct_bravo_fg_unfocused_blocked"]=be.sequence_blocked(tb,foreground=True)
    G["direct_dead_hwnd_blocked"]=be.sequence_blocked({"pid":ta["pid"],"window_id":1},foreground=False)
    # positive end-to-end: Alpha already focused, run_steps foreground click
    call("g_runsteps_fg_alpha_focused",{"action":"run_steps","steps":[{"action":"click","element":0,"delivery_mode":"foreground"}]})
    call("g_shot_alpha2",{"action":"program","code":"shot()"})
    # foreground switch: user raises Bravo outside Hermes; same Alpha capture; foreground step must refuse before input
    raise_external(tb["window_id"])
    G["fg_hwnd_is_bravo_after_switch"]=fg()==tb["window_id"]
    G["direct_alpha_fg_after_switch_blocked"]=be.sequence_blocked(ta,foreground=True)
    call("g_runsteps_fg_alpha_after_switch",{"action":"run_steps","steps":[{"action":"click","element":0,"delivery_mode":"foreground"},{"action":"type","text":"SHOULD-NOT-LAND","delivery_mode":"foreground"}]})
    G["fg_hwnd_after_refusal"]=fg()
    print("GUARD",json.dumps(G)); json.dump(G,open(f"{OUT}/guard.json","w"),indent=1)

def main():
    from tools.computer_use import program
    print("program.available()",program.available())
    lw=call("list_windows",{"action":"list_windows"})
    guard_section(lw.get("windows",[]))
    som=call("capture_alpha_som",{"action":"capture","mode":"som","app":"AlphaApp"})
    # single-action foreground element click + type on Alpha
    ab=find_el(som,"Alpha Button")
    if ab: call("fg_click_alpha_button",{"action":"click","element":ab[0]["index"],"delivery_mode":"foreground","bring_to_front":True})
    som=call("capture_after_click",{"action":"capture","mode":"som","app":"AlphaApp"})
    af=find_el(som,"Alpha Field")
    if af:
        call("fg_click_alpha_field",{"action":"click","element":af[0]["index"],"delivery_mode":"foreground"})
        call("fg_key_selectall",{"action":"key","keys":"ctrl+a","delivery_mode":"foreground"})
        call("fg_type_alpha",{"action":"type","text":"cua9-single-alpha","delivery_mode":"foreground"})
    # notebook: bind Bravo, press + live type
    call("prog_shot0",{"action":"program","code":"shot()"})
    call("prog_windows",{"action":"program","code":"emit(windows.map(function(w){return [w.pid,w.window_id,w.app,w.title]}))"})
    call("prog_bind_bravo",{"action":"program","code":bind_js("CUA9 Bravo")})
    call("prog_shot_bravo",{"action":"program","code":"shot()"})
    call("prog_press_bravo",{"action":"program","code":"var w=bindApp(); emit(target); w.press('Bravo Button');"})
    call("prog_live_type_bravo",{"action":"program","code":"live(function*(){ yield refresh(); var f=find(/Bravo Field/i); emit(f.length); if(f.length===1 && f[0].center){ click(...f[0].center); key('ctrl+a'); type('cua9-nb-bravo'); } })"})
    # wrong-window refusal: bound to Bravo, ask for Alpha's control
    call("prog_wrong_window_press_alpha",{"action":"program","code":"var w=bindApp(); w.press('Alpha Button');"})
    # modal: bind Alpha, open modal, then try to press Alpha Button behind it
    call("prog_bind_alpha",{"action":"program","code":bind_js("CUA9 Alpha")})
    call("prog_shot_alpha",{"action":"program","code":"shot()"})
    call("prog_open_modal",{"action":"program","code":"var w=bindApp(); w.press('Open Modal');"})
    time.sleep(1)
    call("list_windows_modal",{"action":"list_windows"})
    call("prog_shot_modal",{"action":"program","code":"shot()"})
    call("prog_press_alpha_behind_modal",{"action":"program","code":"var w=bindApp(); emit(target); w.press('Alpha Button');"})
    som=call("capture_alpha_modal",{"action":"capture","mode":"som","app":"AlphaApp"})
    ab=find_el(som,"Alpha Button")
    if ab: call("fg_click_alpha_behind_modal",{"action":"click","element":ab[0]["index"],"delivery_mode":"foreground"})
    call("prog_modal_ok",{"action":"program","code":"live(function*(){ yield refresh(); var f=find(/Modal OK/i); emit(f.length); if(f.length===1 && f[0].center) click(...f[0].center); })"})
    json.dump(results,open(f"{OUT}/probe.json","w"),indent=1,default=str)
    print("FINAL fixture log:\n"+"\n".join(lines()))
if __name__=="__main__": main()
