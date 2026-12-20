"""Diagnose bound press AX read on the real driver (disposable CI only)."""
import json, os, sys
sys.argv.append("--embedded-direct")
sys.path.insert(0, os.path.dirname(__file__))
import probe
probe.install_test_spawn()
from tools.computer_use.tool import handle_computer_use, _get_backend
from tools.computer_use import native_ax as axr
SID = "cua10-diag"
print(json.loads(handle_computer_use({"action": "program", "code": "shot()"}, session_id=SID, task_id=None)).get("target"))
b = _get_backend(SID)
t = json.loads(handle_computer_use({"action": "list_windows"}, session_id=SID, task_id=None))["windows"]
w = [x for x in t if x["app_name"] == "CUA8Fixture"][0]
target = {"pid": w["pid"], "window_id": w["window_id"]}
def summ(sc):
    return {k: (v if k != "elements" else {"n": len(v), "labels": [(e.get("index"), e.get("role"), e.get("label") or e.get("title"), e.get("element_token")) for e in v][:14], "keys": sorted(v[0].keys()) if v else []}) for k, v in sc.items() if not (isinstance(v, str) and len(v) > 600)}
for q in (None, "Bravo", "bravo"):
    args = {**b._gws_args(), **target, "include_screenshot": False}
    if q: args["query"] = q
    if b._session.supports_input_value("get_window_state", "timeout_ms", 4000): args["timeout_ms"] = 4000
    print("\n### query", q, "args", {k: v for k, v in args.items()})
    print("supports query/include_screenshot:", [b._session.supports_input_property("get_window_state", k) for k in ("query", "include_screenshot")])
    try:
        out = b._call_capture_tool("get_window_state", args)
        sc = out.get("structuredContent") or {}
        print("top keys", sorted(out.keys()), "isError", out.get("isError"))
        print(json.dumps(summ(sc), default=str)[:3000])
        try:
            r = axr.parse_read(sc, args); print("parse_read OK", r.status, len(r.capture.elements) if r.capture else None)
        except Exception as e:
            print("parse_read ValueError:", repr(e))
    except Exception as e:
        print("call error", repr(e))
try:
    c = b.capture_for_press(app="CUA8Fixture", label="Bravo", **target); print("capture_for_press OK", [(e.index, e.label) for e in c.elements])
except Exception as e:
    print("capture_for_press error", repr(e))
