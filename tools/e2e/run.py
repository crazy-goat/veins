#!/usr/bin/env python3
"""End to end tests of a packed Veins: from a design to the factory files, without a language model.
usage: run.py <veins_linux_amd64.tar.gz> --out <dir> [--old <older archive>] [--only <part>,...] [--jobs 2] [--library <dir>]
Parts: update, mcp, window, and the names of boards.json. --library copies a fetched part library and saves the download.
Python 3, standard library only. The programs run in an empty home; <dir> keeps each board, output and picture."""
import sys, os, re, json, time, shutil, signal, hashlib, tarfile, zipfile, argparse, subprocess, threading, traceback
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
CHECK = os.path.join(REPO, "tools", "gerbercheck", "check.py")
LAYERS = ["F_Cu.gtl", "B_Cu.gbl", "F_Mask.gts", "B_Mask.gbs", "Edge_Cuts.gm1", "PTH.drl", "NPTH.drl", "F_Silkscreen.gto"]
PROGRAMS = ["veins", "veins-mcp", "veins-desktop", "libwgpu_native.so"]
STEP_SECONDS = 1800

class Fault(Exception): pass

def need(ok, words):
    if not ok: raise Fault(words)

def unpack(archive, to):
    os.makedirs(to)
    with tarfile.open(archive) as t: t.extractall(to, filter="data")
    return os.path.join(to, "veins_linux_amd64", "bin")

class Run:
    """One test: its directory, its programs and a log of each command."""
    def __init__(self, name, out, home, bin_):
        self.dir, self.bin = os.path.join(out, name), bin_
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("VEINS_", "XDG_"))}
        self.env |= {"HOME": home, "VEINS_NO_OPEN": "1"}
        os.makedirs(self.dir)

    def log(self, words):
        with open(os.path.join(self.dir, "log.txt"), "a") as f: f.write(words.rstrip() + "\n")

    def cmd(self, program, *args, code=0, env=None, seconds=STEP_SECONDS):
        start = time.time()
        p = subprocess.Popen([os.path.join(self.bin, program), *args], cwd=self.dir, env=self.env | (env or {}), text=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        try: out, err = p.communicate(timeout=seconds)
        except subprocess.TimeoutExpired:
            os.killpg(p.pid, signal.SIGKILL); p.communicate()
            raise Fault(f"{program} {' '.join(args)}: not done after {seconds} s")
        self.log(f"$ {program} {' '.join(args)}\n{out}{err}[exit {p.returncode}, {time.time() - start:.1f} s]\n")
        need(p.returncode == code, f"{program} {' '.join(args)}: exit {p.returncode}, not {code}: {(err or out).strip()[:400]}")
        return out

    def json(self, *args):
        out = self.cmd("veins", *args, "--json")
        try: return json.loads(out)
        except ValueError: raise Fault(f"veins {' '.join(args)} --json: stdout is not one JSON value")

def first_json(text):
    return json.JSONDecoder().raw_decode(text[text.index("\n{") + 1:])[0]

def design(run, b):
    """Writes <name>.board.json from the source of boards.json."""
    board = b["name"] + ".board.json"
    kind, _, what = b["from"].partition(":")
    if kind == "help":
        with open(os.path.join(run.dir, board), "w") as f: json.dump(first_json(run.cmd("veins", "help", *what.split())), f, indent=1)
        return board
    if kind == "script":
        text = run.cmd("veins", "help", *what.split())
        with open(os.path.join(run.dir, b["name"] + ".lua"), "w") as f: f.write(text[text.index("\nboard{") + 1:])
        run.cmd("veins", "build", b["name"] + ".lua", "--out", board)
        return board
    source = os.path.join(REPO, what)
    parts = os.path.join(os.path.dirname(source), "parts")
    if os.path.isdir(parts): shutil.copytree(parts, os.path.join(run.dir, "parts"))
    shutil.copy(source, os.path.join(run.dir, board))
    return board

def factory_files(run, name, gerber):
    """The files are there, the zip holds the same, and a reader that shares no code with Veins finds the board in them."""
    path = lambda suf: os.path.join(gerber, f"{name}-{suf}")
    for suf in LAYERS + ["parts.csv", "positions.csv", "order.txt"]:
        need(os.path.isfile(path(suf)) and os.path.getsize(path(suf)), f"the factory file {name}-{suf} is missing or empty")
    zips = [os.path.join(d, f) for d in (run.dir, gerber) for f in os.listdir(d) if f == f"{name}-upload-to-factory.zip"]
    need(zips, "there is no zip for the factory")
    with zipfile.ZipFile(zips[0]) as z:
        for suf in LAYERS:
            need(f"{name}-{suf}" in z.namelist(), f"{name}-{suf} is not in the zip")
            need(z.read(f"{name}-{suf}") == open(path(suf), "rb").read(), f"{name}-{suf} in the zip is another file")
    p = subprocess.run([sys.executable, "-B", CHECK, os.path.join(run.dir, name + ".board.json"), os.path.join(run.dir, name + ".routed.json"),
                        gerber, "--parts", os.path.join(run.dir, "parts"), "--png", os.path.join(run.dir, "factory.png")], text=True, capture_output=True)
    run.log("$ gerbercheck\n" + p.stdout + p.stderr)
    need(p.returncode == 0, "the factory files are not the board: " + " ".join((p.stdout[p.stdout.find("FAIL"):] + p.stderr).split())[:500])

def clean(c):
    need(c["ok"] and c["errors"] == 0 and c["open"] == 0, f"check: {c['errors']} errors, {c['open']} open: {json.dumps(c['findings'])[:400]}")

def board(run, b):
    name, start = b["name"], time.time()
    file = design(run, b)
    for step in ("place", "route", "finish"): done = run.json(step, file)
    last = done["finished"][-1]
    need(done["state"] == "done" and not last["missing"] and not last["verify_errors"], f"finish: {done['says'][:300]}")
    clean(run.json("check", file))
    # Without a test there are no factory files: the program writes the first ones.
    run.cmd("veins", "test", file, *([] if json.load(open(os.path.join(run.dir, file))).get("tests") else ["--first"]))
    run.cmd("veins", "export", file, "--out", "gerber")
    factory_files(run, name, os.path.join(run.dir, "gerber"))
    run.cmd("veins", "export", file, "--kicad", "--out", "kicad")
    need(any(f.endswith(".kicad_pcb") for f in os.listdir(os.path.join(run.dir, "kicad"))), "no KiCad file")
    run.cmd("veins", "manual", file)
    page = open(os.path.join(run.dir, name + ".manual.html")).read()
    # A mounting hole (type M3) is nothing to solder.
    lost = [p["ref"] for p in json.load(open(os.path.join(run.dir, file)))["parts"] if not re.fullmatch(r"M\d+(\.\d+)?", p.get("type", "")) and not re.search(rf"\b{re.escape(p['ref'])}\b", page)]
    need(not lost, f"the manual does not name {', '.join(lost)}")
    for view in ("board", "schematic"): run.cmd("veins", "show", file, "--view", view, "--out", view + ".svg")
    got = {"vias": last["vias"], "copper_mm": round(last["copper_mm"]), "seconds": round(time.time() - start)}
    over = [f"{k} {got[k]}, limit {b['limits'][k]}" for k in b["limits"] if got[k] > b["limits"][k]]
    need(not over, "over the limit: " + "; ".join(over))
    return ", ".join(f"{k} {v} (limit {b['limits'].get(k, '-')})" for k, v in got.items())

def mcp(run):
    """The recorded calls of mcp-calls.json, one server for all, as an agent makes them."""
    err = open(os.path.join(run.dir, "stderr.txt"), "w")
    p = subprocess.Popen([os.path.join(run.bin, "veins-mcp")], cwd=run.dir, env=run.env, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err)
    alarm = threading.Timer(STEP_SECONDS, p.kill); alarm.start()
    number = 0
    def ask(method, params):
        nonlocal number
        number += 1
        p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": number, "method": method, "params": params}) + "\n"); p.stdin.flush()
        line = p.stdout.readline()
        run.log(f"> {method} {json.dumps(params)[:2000]}\n< {line[:4000]}")
        need(line, f"the server ended at {method}")
        answer = json.loads(line)
        need(answer.get("id") == number and "result" in answer, f"{method}: {line[:300]}")
        return answer["result"]
    try:
        ask("initialize", {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "e2e", "version": "1"}})
        tools = {t["name"] for t in ask("tools/list", {})["tools"]}
        calls = json.load(open(os.path.join(HERE, "mcp-calls.json")))
        for c in calls:
            need(c["tool"] in tools, f"there is no tool {c['tool']}")
            for _ in range(60):
                r = ask("tools/call", {"name": c["tool"], "arguments": c["arguments"]})
                text = " ".join(x.get("text", "") for x in r["content"])
                # Only route_status is asked again: a run goes on behind the call.
                if c["expect"] in text or c["tool"] != "route_status": break
            need(bool(r.get("isError")) == c.get("error", False) and c["expect"] in text, f"{c['tool']}: no \"{c['expect']}\" in the answer: {text[:400]}")
            if c.get("picture"): need(any(x["type"] == "image" and len(x["data"]) > 1000 for x in r["content"]), f"{c['tool']}: no picture")
        p.stdin.close()
        need(p.wait(30) == 0, f"the server ended with {p.returncode}")
    finally: alarm.cancel(); p.kill(); p.wait(); err.close()
    clean(run.json("check", "lamp.board.json"))
    factory_files(run, "lamp", os.path.join(run.dir, "lamp-gerber"))
    return f"{len(calls)} calls"

def update(run, archive, old, version):
    """An older published program updates itself to the candidate, and goes back. The list of releases is a local file."""
    need(old, "give an older archive with --old")
    bin_ = unpack(old, os.path.join(run.dir, "old"))
    new = unpack(archive, os.path.join(run.dir, "new"))
    rel = os.path.join(run.dir, "release"); os.makedirs(rel)
    sums = {n: hashlib.sha256(open(os.path.join(bin_, n), "rb").read()).digest() for n in PROGRAMS}
    shutil.copy(archive, os.path.join(rel, "veins_linux_amd64.tar.gz"))
    with open(os.path.join(rel, "checksums.txt"), "w") as f:
        f.write(hashlib.sha256(open(archive, "rb").read()).hexdigest() + "  veins_linux_amd64.tar.gz\n")
    run.bin = bin_
    before = run.cmd("veins", "version")
    # The candidate gets a high number in the channel of the old program: each build finds only its own channel.
    tag = "v0.0.0-dev.999999" if "-dev." in before else "v999.0.0"
    assets = [{"name": n, "browser_download_url": f"file://{rel}/{n}"} for n in ("veins_linux_amd64.tar.gz", "checksums.txt")]
    with open(os.path.join(rel, "releases.json"), "w") as f: json.dump([{"tag_name": tag, "assets": assets}], f)
    env = {"VEINS_UPDATE_URL": f"file://{rel}/releases.json"}
    need(tag in run.cmd("veins", "update", "--check", env=env), "update --check does not name the candidate")
    run.cmd("veins", "update", env=env)
    after = run.cmd("veins", "version")
    need(after == version, f"after the update the version is {after.strip()}, not {version.strip()}")
    for n in PROGRAMS: need(open(os.path.join(bin_, n), "rb").read() == open(os.path.join(new, n), "rb").read(), f"{n} is not the one of the candidate")
    run.cmd("veins", "update", "--back", env=env)
    need(run.cmd("veins", "version") == before, "update --back does not bring the old version back")
    for n in PROGRAMS: need(hashlib.sha256(open(os.path.join(bin_, n), "rb").read()).digest() == sums[n], f"{n} is not back")
    for d in ("old", "new", "release"): shutil.rmtree(os.path.join(run.dir, d))
    return f"{before.split()[1]} -> {version.split()[1]} -> {before.split()[1]}"

def window(run):
    """Clicks in the window make the tracks; then the real window opens on the display and stays."""
    shutil.copy(os.path.join(REPO, "examples", "shape.board.json"), run.dir)
    # Points of a window of 1400 x 900: the yellow button is "Draw the tracks", then "Finish and optimize".
    button = "click=197,672"
    shot = lambda out, *steps: run.cmd("veins-desktop", "shot", "shape.board.json", out, "1400x900", *steps, seconds=300)
    routed = os.path.join(run.dir, "shape.routed.json")
    shot("1-parts.png", "wait=2000")
    need(not os.path.exists(routed), "there are tracks before the click")
    shot("2-tracks.png", "wait=2000", button, "wait=20000")
    need(os.path.exists(routed), "a click on \"Draw the tracks\" makes no tracks")
    clean(run.json("check", "shape.board.json"))
    shot("3-schematic.png", "wait=2000", "click=110,137", "wait=2000")
    shot("4-three.png", "wait=2000", "click=503,50", "wait=5000")
    pictures = [open(os.path.join(run.dir, f), "rb").read() for f in sorted(os.listdir(run.dir)) if f.endswith(".png")]
    need(len(set(pictures)) == 4 and all(p[:4] == b"\x89PNG" and len(p) > 20000 for p in pictures), "a click changes nothing in the picture")
    if not os.environ.get("DISPLAY"): raise Fault("there is no display for the real window: start with xvfb-run")
    log = open(os.path.join(run.dir, "window.txt"), "w")
    env = {k: v for k, v in run.env.items() if k not in ("VEINS_NO_OPEN", "WAYLAND_DISPLAY")}
    p = subprocess.Popen([os.path.join(run.bin, "veins-desktop"), "shape.board.json"], cwd=run.dir, env=env, stdout=log, stderr=log)
    try:
        time.sleep(20)
        need(p.poll() is None, f"the window ended by itself with {p.returncode}")
        if shutil.which("import"):
            done = subprocess.run(["import", "-window", "root", os.path.join(run.dir, "5-screen.png")], timeout=60, text=True, capture_output=True)
            run.log("$ import\n" + done.stdout + done.stderr)
    finally:
        p.terminate()
        try: p.wait(10)
        except subprocess.TimeoutExpired: p.kill()
        log.close()
    return "4 pictures, the window stays open"

def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("archive"); a.add_argument("--out", required=True); a.add_argument("--old"); a.add_argument("--only")
    a.add_argument("--jobs", type=int, default=2); a.add_argument("--library")
    o = a.parse_args()
    out = os.path.abspath(o.out)
    if os.path.exists(out): sys.exit(f"e2e: {out} exists; give a new directory")
    home = os.path.join(out, "home"); os.makedirs(home)
    bin_ = unpack(o.archive, os.path.join(out, "program"))
    boards = {b["name"]: b for b in json.load(open(os.path.join(HERE, "boards.json")))}
    names = o.only.split(",") if o.only else ["update", "mcp", "window", *boards]
    unknown = set(names) - {"update", "mcp", "window", *boards}
    if unknown: sys.exit(f"e2e: no such part: {', '.join(sorted(unknown))}")
    first = Run("first", out, home, bin_)
    results = {}
    version = first.cmd("veins", "version")
    print("e2e:", version.strip(), flush=True)
    if any(b in boards for b in names):
        if o.library: shutil.copytree(o.library, os.path.join(home, ".cache", "veins", "libraries"))
        else: first.cmd("veins", "parts", "fetch", "all-footprints", "all-symbols")
    def one(name):
        start = time.time()
        try:
            run = Run(name, out, home, bin_)
            said = (update(run, os.path.abspath(o.archive), o.old and os.path.abspath(o.old), version) if name == "update"
                    else mcp(run) if name == "mcp" else window(run) if name == "window" else board(run, boards[name]))
            results[name] = (True, said)
        except Fault as f: results[name] = (False, str(f))
        except Exception: results[name] = (False, "the test itself broke: " + traceback.format_exc())
        print(f"{'ok  ' if results[name][0] else 'FAIL'} {name} ({time.time() - start:.0f} s): {results[name][1]}", flush=True)
    # The window first and alone: its waits are short.
    if "window" in names: one("window")
    with ThreadPoolExecutor(o.jobs) as pool: list(pool.map(one, [n for n in names if n != "window"]))
    failed = [n for n in names if not results[n][0]]
    rows = "\n".join(f"| {n} | {'ok' if results[n][0] else '**failed**'} | {' '.join(results[n][1].split()).replace('|', '/')[:600]} |" for n in names)
    with open(os.path.join(out, "summary.md"), "w") as f: f.write(f"{version}\n| Test | Result | |\n|---|---|---|\n{rows}\n")
    shutil.rmtree(os.path.join(out, "program")); shutil.rmtree(home)
    print(f"e2e: {len(names) - len(failed)} of {len(names)} passed" + (f"; failed: {', '.join(failed)}" if failed else ""))
    return 1 if failed else 0

if __name__ == "__main__": sys.exit(main())
