"""Live Hermes computer_use probe against the synthetic fixture (disposable CI only)."""
import base64, json, os, sys, time, traceback

OUT = os.environ["PROBE_OUT"]
LOG = os.environ["FIXTURE_LOG"]
os.makedirs(OUT, exist_ok=True)
results = []


def log_lines():
    try:
        return open(LOG).read().splitlines()
    except OSError:
        return []


def clicks(name):
    return sum(1 for l in log_lines() if f"click {name} " in l)


def strip(obj, tag):
    """Save any image payloads to files, return a printable summary."""
    n = [0]

    def walk(o):
        if isinstance(o, dict):
            r = {}
            for k, v in o.items():
                if isinstance(v, str) and len(v) > 2000 and k in ("data", "image", "screenshot", "image_base64", "png"):
                    n[0] += 1
                    p = f"{OUT}/{tag}-{n[0]}.png"
                    try:
                        open(p, "wb").write(base64.b64decode(v.split(",")[-1]))
                    except Exception:
                        pass
                    r[k] = f"<image {len(v)} b64 chars -> {p}>"
                elif isinstance(v, str) and v.startswith("data:image"):
                    n[0] += 1
                    p = f"{OUT}/{tag}-{n[0]}.png"
                    open(p, "wb").write(base64.b64decode(v.split(",", 1)[1]))
                    r[k] = f"<data-url image -> {p}>"
                else:
                    r[k] = walk(v)
            return r
        if isinstance(o, list):
            return [walk(x) for x in o]
        if isinstance(o, str) and len(o) > 4000:
            return o[:4000] + "...<trunc>"
        return o

    return walk(obj), n[0]


def call(tag, args):
    from tools.computer_use.tool import handle_computer_use
    t0 = time.monotonic()
    before = {"Alpha": clicks("Alpha"), "Bravo": clicks("Bravo"), "lines": len(log_lines())}
    try:
        raw = handle_computer_use(args, session_id="cua10-probe", task_id=None)
        obj = json.loads(raw) if isinstance(raw, str) else raw
    except Exception as e:
        obj = {"exception": repr(e), "tb": traceback.format_exc()[-3000:]}
    dt = round(time.monotonic() - t0, 3)
    time.sleep(0.4)
    after = {"Alpha": clicks("Alpha"), "Bravo": clicks("Bravo"), "lines": len(log_lines())}
    summary, images = strip(obj, tag)
    rec = {"tag": tag, "args": args, "seconds": dt, "images_saved": images,
           "fixture_before": before, "fixture_after": after,
           "new_fixture_events": log_lines()[before["lines"]:], "result": summary}
    results.append(rec)
    print(f"=== {tag} ({dt}s) images={images} fixture {before} -> {after}")
    print(json.dumps(summary, default=str)[:3500])
    return obj


def install_test_spawn():
    """Test harness only (production code untouched): spawn `cua-driver serve --embedded` directly as a child of
    this runner-shell process tree, per upstream EMBEDDING.md, instead of production's `open -a CuaDriver.app`
    (which runs under the separate com.trycua.driver TCC identity this disposable runner has not granted)."""
    from tools.computer_use import cua_backend_daemon as d
    d._embedded_daemon_spawn_command = lambda driver_cmd, serve_args, *, platform, app_path=None: [driver_cmd, *serve_args]
    print("TEST HARNESS: direct embedded spawn installed")


def main():
    if "--embedded-direct" in sys.argv:
        install_test_spawn()
    from tools.computer_use import program
    print("quickjs program.available() =", program.available())
    call("list_windows", {"action": "list_windows"})
    call("capture_som", {"action": "capture", "mode": "som", "app": "CUA8Fixture"})
    call("capture_ax", {"action": "capture", "mode": "ax", "app": "CUA8Fixture"})
    cap = call("capture_vision", {"action": "capture", "mode": "vision", "app": "CUA8Fixture"})
    # single element click on Alpha, independently verified via fixture log
    som = call("capture_som2", {"action": "capture", "mode": "som", "app": "CUA8Fixture"})
    txt = json.dumps(som, default=str)
    idx = None
    for el in (som.get("elements") or []) if isinstance(som, dict) else []:
        if isinstance(el, dict) and "Alpha" in str(el.get("label", "")):
            idx = el.get("index")
    print("Alpha element index:", idx)
    if idx is not None:
        call("click_alpha_element", {"action": "click", "element": idx, "capture_after": True})
    # program path (QuickJS notebook)
    call("program_shot", {"action": "program", "code": "shot()"})
    call("program_press_bravo", {"action": "program",
                                 "code": "var w = bindApp(); emit(windows.length); emit(target); w.press('Bravo');"})
    call("program_press_missing_negative", {"action": "program",
                                 "code": "var w = bindApp(); w.press('Charlie');"})
    call("program_live_type", {"action": "program", "code": (
        "live(function*(){ yield refresh(); const f = find(/seed-text/i); emit(f.length);"
        " if (f.length===1 && f[0].center) { click(...f[0].center); key('cmd+a'); type('cua8-sentinel'); } })")})
    try:
        from tools.computer_use import cua_backend as cb
        import subprocess
        drv = os.environ["HERMES_CUA_DRIVER_CMD"]
        for socks in [p for p in os.popen("ls /tmp/*cua* $TMPDIR/*cua* 2>/dev/null").read().split() if p.endswith(".sock")][:3]:
            r = subprocess.run([drv, "call", "check_permissions", "--socket", socks], capture_output=True, text=True, timeout=10)
            print("check_permissions via", socks, r.returncode, (r.stdout or r.stderr)[:1500])
    except Exception as e:
        print("perm-sock probe error", e)
    json.dump(results, open(f"{OUT}/probe.json", "w"), indent=1, default=str)
    print("FINAL fixture log:\n" + "\n".join(log_lines()))
    print("FINAL counts Alpha=%d Bravo=%d Charlie=%d typed=%s" % (clicks("Alpha"), clicks("Bravo"), clicks("Charlie"),
          any("text cua8-sentinel" in l for l in log_lines())))


if __name__ == "__main__":
    main()
