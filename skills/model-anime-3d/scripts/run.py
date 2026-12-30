#!/usr/bin/env python3
"""One command for every step (Windows, macOS, Linux; needs only Python 3.9+ and Blender 5.3+).
  python run.py check                         are Blender and the other tools installed?
  python run.py new       --project DIR       new character folder with a character.json to fill in
  python run.py figures   --project DIR       find the figures on the reference sheet
  python run.py measure VIEW [STEP]           grid and outline table of one view
  python run.py model     --project DIR       build the model quickly, check it, compare it with the drawing
  python run.py compare [VIEW ...]            compare again without building
  python run.py grid VIEW LEFT RIGHT BOTTOM TOP   drawing and model under the same measuring grid, to read outlines off point by point
  python run.py rounds                        every correction round so far: what got closer, what got worse
  python run.py build                         full build with cloth and hair simulation: .blend, .glb, .fbx, textures
  python run.py poses                         the model bent like in an animation: hands, elbows, hips, knees (part of 'model' too)
  python run.py unity                         light, rigged FBX for Unity (Humanoid bone names, T-pose, textures beside it), checked after opening it again
  python run.py library [CLIP ...]            animation library: rig, 24 clips + own clips, movement check
  python run.py storyboard|lines|frames CLIP  12 reference frames: draw them | lay the pose lines over them | compare with the result
  python run.py animation CLIP                add one own clip: build, movement check, comparison with its reference frames, video
  python run.py render|export [CLIP ...]      transparent PNG + MP4 + contact sheet | .blend, GLB, FBX; every file is checked
  python run.py report                        all results as one PASS / FAIL list
Default project folder: the current one. --jobs N: how many Blenders at once."""
import argparse, json, os, platform, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(HERE, "blender"); SKILL = os.path.dirname(HERE); MIN = (5, 3)
for s in (sys.stdout, sys.stderr):
    try: s.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError: pass
# ------------------------------------------------------------ Blender
def candidates():
    if os.environ.get("BLENDER"): yield os.environ["BLENDER"]
    if shutil.which("blender"): yield shutil.which("blender")
    if os.name == "nt":
        import winreg
        for root in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
            for sub in (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"):
                try: key = winreg.OpenKey(root, sub)
                except OSError: continue
                for i in range(winreg.QueryInfoKey(key)[0]):
                    try:
                        k = winreg.OpenKey(key, winreg.EnumKey(key, i))
                        if winreg.QueryValueEx(k, "DisplayName")[0].lower().startswith("blender"): yield os.path.join(winreg.QueryValueEx(k, "InstallLocation")[0], "blender.exe")
                    except OSError: pass
        for v in ("ProgramFiles", "LOCALAPPDATA"):
            d = os.path.join(os.environ.get(v, ""), "Blender Foundation" if v == "ProgramFiles" else "Programs")
            if os.path.isdir(d): yield from (os.path.join(d, x, "blender.exe") for x in sorted(os.listdir(d), reverse=True) if x.lower().startswith("blender"))
    else: yield from ("/Applications/Blender.app/Contents/MacOS/Blender", os.path.expanduser("~/Applications/Blender.app/Contents/MacOS/Blender"), "/snap/bin/blender")
def version(p):
    try: m = re.search(r"Blender (\d+)\.(\d+)(?:\.(\d+))?", subprocess.run([p, "--version"], capture_output=True, text=True, timeout=60).stdout); return tuple(int(x or 0) for x in m.groups()) if m else None
    except (OSError, subprocess.TimeoutExpired): return None
def find_blender():
    seen = {}; best = None
    for p in candidates():
        if p and os.path.isfile(p) and os.path.realpath(p) not in seen:
            v = seen[os.path.realpath(p)] = version(p)
            if v and v[:2] >= MIN and (best is None or v > best[1]): best = (p, v)
    return best, seen
BLENDER = None
def blender():
    global BLENDER
    if not BLENDER:
        best, seen = find_blender()
        if not best: sys.exit(f"Blender {MIN[0]}.{MIN[1]} or newer was not found{' (only: ' + ', '.join('.'.join(map(str, v)) for v in seen.values() if v) + ')' if seen else ''}. Run scripts/setup_windows.ps1 or scripts/setup_mac.sh, or set the variable BLENDER to its full path.")
        BLENDER = best[0]
    return BLENDER
# ------------------------------------------------------------ jobs
class Failed(Exception): pass
def job(script, *args, blend=None, name=None, env=None):
    """one headless Blender; shows only its important lines, the full log goes to <project>/logs"""
    name = name or "_".join([script[:-3], *[str(a) for a in args[:2] if not os.path.sep in str(a)]]); logs = os.path.join(PROJECT, "logs"); os.makedirs(logs, exist_ok=True); log = os.path.join(logs, re.sub(r"[^\w.-]", "-", name)[:80] + ".log")
    if blend and not os.path.exists(blend): raise Failed(f"{os.path.relpath(blend, PROJECT)} does not exist yet. Run the earlier step first (model, build or library).")
    cmd = [blender(), "-b", "--factory-startup"] + ([blend] if blend else []) + ["--python-exit-code", "1", "--python", os.path.join(B, script), "--", *map(str, args)]
    with open(log, "w", encoding="utf-8") as f: rc = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, env={**os.environ, "CHAR_PROJECT": PROJECT, "PYTHONDONTWRITEBYTECODE": "1", **(env or {})}).returncode
    T = open(log, encoding="utf-8", errors="replace").read().splitlines(); keep = [l for l in T if l.startswith(("! ", "  ")) and not l.startswith("  File")] if script == "measure.py" else [l for l in T if l.startswith("! ") and not l.startswith("! part")]
    if keep: print("\n".join(l[2:] if l.startswith("! ") else l for l in keep), flush=True)
    if rc: raise Failed(f"{script} stopped. " + (next((l for l in reversed(T) if re.match(r"\w*(Error|Exception)\b", l)), "") if not any(l.startswith("! ERROR") for l in T) else "") + f"  Full log: {log}")
    return T
def parallel(jobs):
    """independent steps at the same time"""
    with ThreadPoolExecutor(max(1, JOBS)) as ex: fs = [ex.submit(job, *a, **k) for a, k in jobs]; errs = [f.exception() for f in fs if f.exception()]
    if errs: raise errs[0]
def split(ids, n): n = max(1, min(n, len(ids))); return [ids[i::n] for i in range(n)]
j = lambda *a, **k: (a, k)
def clips(sel=None):
    d = json.load(open(os.path.join(SKILL, "settings", "animations.json"), encoding="utf-8"))["clips"]; a = os.path.join(PROJECT, "animations")
    for f in sorted(os.listdir(a)) if os.path.isdir(a) else []:
        if f.endswith(".json"): d.append(json.load(open(os.path.join(a, f), encoding="utf-8")))
    N = {c["id"]: f"{c['id']}_{c['name']}" for c in d}; bad = [s for s in sel or [] if s not in N]
    if bad: sys.exit(f"No animation called {', '.join(bad)}. There are: {', '.join(N)}")
    return {k: N[k] for k in (sel or N)}
P_ = lambda *p: os.path.join(PROJECT, *p)
MODEL = lambda: P_("out", "Model_Preview.blend"); MASTER = lambda: P_("library", "Animation_Master.blend"); BEST = lambda: P_("out", "Character.blend") if os.path.exists(P_("out", "Character.blend")) and (not os.path.exists(MODEL()) or os.path.getmtime(P_("out", "Character.blend")) >= os.path.getmtime(MODEL())) else MODEL()
def views():
    f = P_("character.json")
    if not os.path.exists(f): sys.exit(f"No character.json in {PROJECT}. Start with: run.py new --project FOLDER")
    try: return list(json.load(open(f, encoding="utf-8")).get("reference", {}).get("views", {}))
    except json.JSONDecodeError as e: sys.exit(f"character.json is not valid JSON: {e}")
# ------------------------------------------------------------ commands
def tool(cmd, *more):
    p = shutil.which(cmd) or next((q for q in more if q and os.path.exists(q)), None)
    if not p: return None
    try: return (subprocess.run([p, "--version"], capture_output=True, text=True, timeout=30).stdout.strip().splitlines() or ["found"])[0]
    except (OSError, subprocess.TimeoutExpired): return "found"
def c_check(a):
    best, seen = find_blender(); ok = bool(best); print(("OK      " if ok else "MISSING ") + "Blender " + (".".join(map(str, best[1])) if ok else f"{MIN[0]}.{MIN[1]}+ (found: {[v for v in seen.values() if v]})")); print(f"OK      Python {platform.python_version()}")
    for n, v, need in (("Git", tool("git"), "to install or update the skill"), ("GitHub CLI", tool("gh", os.path.join(os.environ.get("ProgramFiles", ""), "GitHub CLI", "gh.exe")), "only to publish your own version")): print(f"OK      {v}" if v else f"missing {n} ({need})")
    print(f"{SKILL}\nReady." if ok else "Run scripts/setup_windows.ps1 (Windows) or scripts/setup_mac.sh (Mac)."); return 0 if ok else 1
def c_new(a):
    if os.path.exists(P_("character.json")): sys.exit(f"{P_('character.json')} exists already; nothing was changed.")
    for d in ("reference", "animations"): os.makedirs(P_(d), exist_ok=True)
    shutil.copy(os.path.join(SKILL, "settings", "character_template.json"), P_("character.json")); print(f"New character in {PROJECT}\n1. put the reference sheet into reference/ (sheet.png)\n2. run.py figures, then fill in character.json (references/measuring.md)")
def c_figures(a): job("measure.py", "FIGURES")
def c_measure(a): job("measure.py", *(a.what or ["front"]))
def c_compare(a, blend=None): V = a.what or views(); parallel([j("compare.py", v, blend=blend or MODEL()) for v in V]) if V else print("No reference.views in character.json: the comparison was skipped")
def c_model(a):
    V = views(); job("build_character.py", name="build_model", env={"CHAR_STAGE": "model", "CHAR_TEXDIV": "2"}); parallel([j("check_model.py", blend=MODEL()), j("preview.py", blend=MODEL()), j("poses.py", blend=MODEL())] + [j("compare.py", v, blend=MODEL()) for v in V])
    if not V: print("No reference.views in character.json: the comparison was skipped")
    else: record(V)
    print("\nNow LOOK at every picture in", P_("compare", "closeups"), "and", P_("compare"))
    print("Name every difference, correct character.json, run model again. Stop only when two rounds in a row show nothing left to improve.")
def record(V):
    """keeps every correction round (settings + close-ups), so that a round that made things worse can be taken back"""
    R = P_("compare", "rounds"); os.makedirs(R, exist_ok=True); n = 1 + max([int(d) for d in os.listdir(R) if d.isdigit()] or [0]); d = os.path.join(R, f"{n:02d}"); os.makedirs(d); shutil.copy(P_("character.json"), d); s = {}
    if os.path.isdir(P_("compare", "closeups")): shutil.copytree(P_("compare", "closeups"), os.path.join(d, "closeups"))
    if os.path.exists(P_("compare", "preview.png")): shutil.copy(P_("compare", "preview.png"), d)
    for v in V:
        e = json.load(open(P_("compare", v + ".json"), encoding="utf-8")); s[v] = {"ok": e["ok"], "outline": e["silhouette_mean"], "lines": e["inner_lines_mean"], "colour": e.get("colour_gap", 0), "open": len(e["differences"]) + len(e.get("notes", []))}
    json.dump(s, open(os.path.join(d, "scores.json"), "w", encoding="utf-8"), indent=1); show_rounds(2)
def show_rounds(last=0):
    R = P_("compare", "rounds"); N = sorted((d for d in os.listdir(R) if d.isdigit()), key=int) if os.path.isdir(R) else []
    if not N: print("No rounds yet: run.py model"); return
    S = {d: json.load(open(os.path.join(R, d, "scores.json"), encoding="utf-8")) for d in N}; print("\nround  view            outline  inner lines  colour  open points")
    for i, d in enumerate(N):
        if last and i < len(N) - last: continue
        old = S[N[i-1]] if i else {}
        for v, e in S[d].items():
            o = old.get(v); w = "" if not o else "  closer" if e["outline"] < o["outline"] - .03 or e["colour"] < o["colour"] - .01 and e["outline"] < o["outline"] + .03 else "  WORSE than the round before" if e["outline"] > o["outline"] + .05 or e["colour"] > o["colour"] + .01 else "  same"
            print(f"{d:>5}  {v:<15} {e['outline']:>6}  {e['lines']:>10}  {e['colour']:>6}  {e['open']:>6}  {'PASS' if e['ok'] else 'FAIL'}{w}")
    print(f"Settings of every round: {R}. To take a round back, copy its character.json over yours.")
def c_rounds(a): show_rounds()
def c_grid(a): views(); job("grid.py", *a.what)
def c_build(a): views(); job("build_character.py", name="build_full"); parallel([j("check_model.py", blend=P_("out", "Character.blend")), j("check_physics.py", blend=P_("out", "Character.blend")), j("preview.py", blend=P_("out", "Character.blend"))] + [j("compare.py", v, blend=P_("out", "Character.blend")) for v in views()])
def c_poses(a): job("poses.py", blend=MODEL())
def c_unity(a): job("export_unity.py", blend=P_("out", "Character.blend")); job("check_unity.py"); print("Copy the whole folder", P_("out", "unity"), "into Assets; then Rig > Animation Type > Humanoid. LOOK at", P_("compare", "unity.png"))
def motion(ids):
    """movement check; where a hand or sleeve touches the clothes the arm gets more room and the clip is made again (at most four times)"""
    ids = list(ids); f = P_("library", "arm_room.json"); room = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else {}
    for n in range(5):
        G = split(ids, JOBS); tmp = [P_("library", "checks", f"_group_{k}.json") for k in range(len(G))]; parallel([j("clip_check.py", ",".join(g), t, blend=MASTER()) for g, t in zip(G, tmp)]); again = set()
        for t in tmp:
            res = json.load(open(t, encoding="utf-8")); os.remove(t)
            for x, v in res.items():
                json.dump({x: v}, open(P_("library", "checks", f"motion_{x}.json"), "w", encoding="utf-8"), indent=1)      # one result per clip
                for side, what, d in re.findall(r"(?:hand|sleeve)([LR])>(\S+) ([\d.]+) mm", "; ".join(v["problems"])):
                    if what == "Char_Head" or "Hair" in what: continue
                    q = room.setdefault(x, {}); again.add(x)
                    for sd in "LR" if re.match(r"(hand|sleeve|cuff)[LR]$", what) else side: q[sd] = round(q.get(sd, 0) + float(d) + 3, 1)
        if not again or n == 4: return
        print(f"\nmore room for the arms: {', '.join(sorted(again))}; building again", flush=True); json.dump(room, open(f, "w", encoding="utf-8"), indent=1); ids = sorted(again); job("build_library.py", blend=MASTER(), env={"CHAR_CLIPS": ",".join(ids)})
def c_library(a):
    N = clips(a.what); room = P_("library", "arm_room.json")
    if not a.what and os.path.exists(room): os.remove(room)
    if not a.what or not os.path.exists(MASTER()): job("rig_face.py", blend=BEST()); job("build_library.py", blend=MASTER()); N = clips()
    else: job("build_library.py", blend=MASTER(), env={"CHAR_CLIPS": ",".join(N)})
    motion(N)
def one(a):
    if len(a.what) != 1: sys.exit("Name one animation, for example: run.py frames C01")
    clips(a.what); return a.what[0]
def frames(m): return lambda a: (one(a), None if os.path.exists(MASTER()) else job("rig_face.py", blend=BEST()), job("frames.py", m, one(a), blend=MASTER()))
def c_animation(a):
    i = one(a); d = P_("animations", i + "_reference")
    if not os.path.isdir(d) or len([f for f in os.listdir(d) if f[0].isdigit()]) < 12: sys.exit(f"{d} needs 12 reference frames (01.png ... 12.png). None available? Draw them first: run.py storyboard {i}")
    if not os.path.exists(MASTER()): job("rig_face.py", blend=BEST())
    job("build_library.py", blend=MASTER(), env={"CHAR_CLIPS": i}); motion([i]); job("frames.py", "COMPARE", i, blend=MASTER()); render([i]); print("\nNow LOOK at the pictures in", P_("library", "checks"), "and at", P_("library", "sheets", clips([i])[i] + ".png"))
def render(ids, whole=False):
    N = clips(ids)
    for n in N.values():                                        # frames of an older version of the clip would be taken for finished ones
        d = P_("library", "png", n)
        if os.path.isdir(d) and any(os.path.getmtime(os.path.join(d, f)) < os.path.getmtime(MASTER()) for f in os.listdir(d)): [os.remove(os.path.join(d, f)) for f in os.listdir(d) if re.fullmatch(re.escape(n) + r"_\d{4}(\.part)?\.png", f)]
    W = P_("library", "work"); G = split(list(N), min(JOBS, 3)); parallel([j("render_clips.py", ",".join(g), blend=MASTER(), name="render_" + g[0]) for g in G]); parallel([j("compose.py", ",".join(g), W, name="compose_" + g[0]) for g in G])
    if whole: job("compose.py", "ALL", W)
    validate(list(N), ["MEDIA"]); shutil.rmtree(W, ignore_errors=True)
def validate(ids, kinds):
    d = P_("library", "checks"); os.makedirs(d, exist_ok=True); parallel([j("validate_files.py", P_("library", "baked.pkl"), os.path.join(d, f"files_{k}_{g[0]}.json"), k, ",".join(g), name=f"validate_{k}_{g[0]}") for k in kinds for g in split(ids, JOBS if k != "ALLGLB" else 1)])
def c_render(a): render(a.what or list(clips()), not a.what)
def c_export(a):
    ids = list(clips(a.what)); W = P_("library", "export_work"); env = {"CHAR_CLIPS": ",".join(ids)}; job("export_clips.py", "BASE", W, blend=MASTER(), env=env); parallel([j("build_library.py", "FILES", blend=MASTER(), env=env)] + [j("export_clips.py", k, W, ",".join(g), blend=os.path.join(W, f"export_{k.lower()}.blend"), name=f"export_{k}_{g[0]}") for k in ("GLB", "FBX") for g in split(ids, JOBS)] + ([] if a.what else [j("export_clips.py", "GLB_ALL", W, blend=os.path.join(W, "export_glb.blend"))]))
    shutil.copy(os.path.join(W, "baked.pkl"), P_("library", "baked.pkl")); validate(ids, ["BLEND", "GLB", "FBX"] + ([] if a.what else ["ALLGLB"])); shutil.rmtree(W, ignore_errors=True)
def c_report(a):
    rows = []; rd = lambda p: json.load(open(p, encoding="utf-8")); c, l = P_("compare"), P_("library", "checks")
    for f in sorted(os.listdir(c)) if os.path.isdir(c) else []:
        if not f.endswith(".json"): continue
        d = rd(os.path.join(c, f))
        if f == "model_check.json": rows += [("model", k, v["ok"], v["text"]) for k, v in d.items()]
        else: rows.append(("compare", f[:-5], d["ok"], f"outline gap {d['silhouette_mean']} on average, 90 % within {d['silhouette_p90']} units" + (f", profile within {d['profile']['max']}" if d.get("profile") else "")))
    for f in sorted(os.listdir(l)) if os.path.isdir(l) else []:
        if not f.endswith(".json"): continue
        d = rd(os.path.join(l, f))
        if f.startswith("motion_"): rows += [("movement", k, v["ok"], "; ".join(v["problems"]) or f"legs {v['leg_gap_mm']} mm apart, nothing crosses") for k, v in d.items()]
        elif f.startswith("files_"): rows += [("file " + f.split("_")[1], k, v["ok"], "" if v["ok"] else json.dumps(v)) for k, v in d.items()]
        elif f.endswith("_frames.json"): rows.append(("reference frames", f[:-12], d["ok"], "; ".join(d["problems"]) or "all 12 frames follow the reference"))
    rows = list({r[:2]: r for r in rows}.values()); [print(f"{'PASS' if r[2] else 'FAIL'}  {r[0]:<17} {r[1]:<32} {r[3]}") for r in rows]; n = sum(not r[2] for r in rows); print(f"\n{len(rows) - n} passed, {n} failed. Numbers do not replace looking at the pictures."); return 1 if n else 0
CMD = dict(check=c_check, poses=c_poses, unity=c_unity, new=c_new, figures=c_figures, measure=c_measure, model=c_model, compare=c_compare, rounds=c_rounds, grid=c_grid, build=c_build, library=c_library, storyboard=frames("DRAW"), lines=frames("LINES"), frames=frames("COMPARE"), animation=c_animation, render=c_render, export=c_export, report=c_report)
if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("command", choices=CMD); p.add_argument("what", nargs="*"); p.add_argument("--project", default="."); p.add_argument("--jobs", type=int, default=max(1, min(4, (os.cpu_count() or 4)//2))); a = p.parse_args(); PROJECT = os.path.abspath(a.project); JOBS = a.jobs; t = time.time()
    try: rc = CMD[a.command](a)
    except Failed as e: print(f"\nFAILED: {e}"); sys.exit(1)
    if a.command not in ("check", "new", "report", "rounds"): print(f"\nDone in {time.time() - t:.0f} s")
    sys.exit(rc if isinstance(rc, int) else 0)
