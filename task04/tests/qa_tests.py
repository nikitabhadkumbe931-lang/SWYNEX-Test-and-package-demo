"""QA tests for booking_state.py (version 2). Usage (from the task04 folder): python tests/qa_tests.py
Writes a log per test to evidence/ with expected vs observed values. Uses temporary folders only."""
import hashlib, json, os, pathlib, subprocess, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from booking_state import *                  # noqa

EV = ROOT / "evidence"; EV.mkdir(exist_ok=True)
PRACTICE = str(ROOT / "input/practice-data.csv")
TI = ROOT / "test_inputs"
results, totals = {}, {}
CUR_TMP = [None]

def chk(log, label, got, want):
    ok = got == want
    log.append(f"{'OK  ' if ok else 'FAIL'} {label}\n       expected: {want!r}\n       observed: {got!r}")
    return ok

def finish(name, title, log, ok):
    if CUR_TMP[0]:
        log[:] = [l.replace(CUR_TMP[0], "<tmp>") for l in log]      # keep temp folder names out of the logs
    log.insert(0, title)
    log.append("RESULT: " + ("PASS" if ok else "FAIL"))
    (EV / f"qa_{name}.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
    results[name] = ok
    totals[name] = sum(1 for l in log if l.startswith(("OK ", "FAIL")))
    print("\n".join(log) + "\n")

def err(fn, exc=BookingError):
    try:
        fn()
    except exc as e:
        return f"{type(e).__name__}: {e}"
    return "no error raised"

def cli(state, *args, offline=True):
    """Run one command in a NEW process (a real restart). Offline = network blocked."""
    script = "tools/offline_run.py" if offline else "booking_state.py"
    r = subprocess.run([sys.executable, script, "--state", state, *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout.strip(), r.stderr.strip()

def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest() if os.path.exists(path) else None

with tempfile.TemporaryDirectory() as tmp:
    CUR_TMP[0] = tmp
    S = os.path.join(tmp, "state.json")

    # ---- T01 normal input, offline, separate process for every command
    log, ok = [], True
    c, o, e = cli(S, "init", PRACTICE);                ok &= chk(log, "init practice-data.csv (exit code, output)", (c, o), (0, f"OK: loaded 24 records into {S}"))
    ok &= chk(log, "offline: network attempts during init", e, "[offline] network attempts: 0")
    c, o, e = cli(S, "summary");                       ok &= chk(log, "status counts at start", o, "status counts: {'open': 3, 'pending': 10, 'closed': 11, 'cancelled': 0}")
    c, o, e = cli(S, "confirm", "BOOKING-0022");       ok &= chk(log, "confirm BOOKING-0022 (Tech-A 10:30 free)", (c, o), (0, "OK: BOOKING-0022 is now pending"))
    c, o, e = cli(S, "complete", "BOOKING-0022");      ok &= chk(log, "complete BOOKING-0022", (c, o), (0, "OK: BOOKING-0022 is now closed"))
    c, o, e = cli(S, "cancel", "BOOKING-0013");        ok &= chk(log, "cancel BOOKING-0013", (c, o), (0, "OK: BOOKING-0013 is now cancelled"))
    c, o, e = cli(S, "summary");                       ok &= chk(log, "status counts after restart", o, "status counts: {'open': 1, 'pending': 10, 'closed': 12, 'cancelled': 1}")
    ok &= chk(log, "offline: network attempts during the last command", e, "[offline] network attempts: 0")
    finish("t01_normal_offline", "T01 normal input, offline, every command in a new process", log, ok)

    # ---- T02 empty / missing input
    log, ok = [], True
    S2 = os.path.join(tmp, "s2.json")
    c, o, _ = cli(S2, "init", str(TI / "header_only.csv"))
    ok &= chk(log, "header-only CSV (exit code, message)", (c, o), (1, "REJECTED (InputError): input has no records (empty file)"))
    ok &= chk(log, "no state file created by the failed init", os.path.exists(S2), False)
    c, o, _ = cli(S2, "init", str(TI / "does_not_exist.csv"))
    ok &= chk(log, "missing CSV file (exit code, starts with)", (c, o.startswith("REJECTED (InputError): input file not found")), (1, True))
    c, o, _ = cli(S2, "summary")
    ok &= chk(log, "command before init (exit code, message)", (c, o), (1, f"REJECTED (StateFileError): state file not found: {S2} (run 'init' first)"))
    cli(S2, "init", str(TI / "simulated_bookings_SYNTHETIC.csv"))
    before = sha(S2)
    c, o, _ = cli(S2, "create", "BOOKING-0300", "Repair", "09:00", "")
    ok &= chk(log, "create with empty technician", (c, o), (1, "REJECTED (MissingValueError): cannot create: technician is missing"))
    c, o, _ = cli(S2, "create", "BOOKING-0300", "Repair", "09:00")
    ok &= chk(log, "create with a missing argument (argparse exit code)", c, 2)
    ok &= chk(log, "state file unchanged after both", sha(S2) == before, True)
    st = BookingStore.load(S2)
    ok &= chk(log, "BOOKING-0108 technician kept empty (not filled in)", st.get("BOOKING-0108")["technician"], "")
    c, o, _ = cli(S2, "confirm", "BOOKING-0108")
    ok &= chk(log, "confirm BOOKING-0108 with missing technician", (c, o), (1, "REJECTED (MissingValueError): cannot confirm BOOKING-0108: technician is missing"))
    open(os.path.join(tmp, "zero.json"), "w").close()
    c, o, _ = cli(os.path.join(tmp, "zero.json"), "summary")
    ok &= chk(log, "0-byte state file reported, not overwritten", (c, o.startswith("REJECTED (StateFileError): state file is corrupted"), os.path.getsize(os.path.join(tmp, "zero.json"))), (1, True, 0))
    finish("t02_empty_missing", "T02 empty and missing input", log, ok)

    # ---- T03 constraint violation: occupied slot
    log, ok = [], True
    S3 = os.path.join(tmp, "s3.json"); cli(S3, "init", PRACTICE); before = sha(S3)
    c, o, e = cli(S3, "confirm", "BOOKING-0006")
    ok &= chk(log, "confirm BOOKING-0006 (Tech-A 14:00 held by BOOKING-0002), offline", (c, o), (1, "REJECTED (SlotOccupiedError): cannot confirm BOOKING-0006: Tech-A at 14:00 is already occupied by BOOKING-0002"))
    c, o, e = cli(S3, "create", "BOOKING-0030", "Repair", "14:00", "Tech-A")
    ok &= chk(log, "create at the occupied slot", (c, o), (1, "REJECTED (SlotOccupiedError): Tech-A at 14:00 is already occupied by BOOKING-0002"))
    ok &= chk(log, "state file unchanged after both rejections", sha(S3) == before, True)
    c, o, e = cli(S3, "cancel", "BOOKING-0003")
    ok &= chk(log, "cancel a closed booking", (c, o), (1, "REJECTED (InvalidTransitionError): cannot cancel BOOKING-0003: status is 'closed' (allowed from: open, pending)"))
    ok &= chk(log, "state file still unchanged", sha(S3) == before, True)
    finish("t03_occupied_slot", "T03 constraint violation: occupied slot and invalid transition", log, ok)

    # ---- T04 offline simulation really blocks the network
    log, ok = [], True
    code = ("import sys; sys.path.insert(0,'.'); from tools.offline import block_network; a=block_network(); import socket\n"
            "tries=[('create_connection', lambda: socket.create_connection(('example.com',80), timeout=1)),\n"
            "       ('getaddrinfo', lambda: socket.getaddrinfo('example.com',80)),\n"
            "       ('socket.connect', lambda: socket.socket().connect(('93.184.216.34',80)))]\n"
            "for n,f in tries:\n"
            "    try: f(); print(n,'CONNECTED')\n"
            "    except OSError as e: print(n,'blocked')\n"
            "print('attempts counted:', len(a))")
    r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True)
    ok &= chk(log, "control: 3 kinds of network call are blocked and counted", r.stdout.strip().splitlines(),
              ["create_connection blocked", "getaddrinfo blocked", "socket.connect blocked", "attempts counted: 3"])
    c, o, e = cli(os.path.join(tmp, "s4.json"), "init", str(TI / "simulated_bookings_SYNTHETIC.csv"))
    ok &= chk(log, "real command with network blocked: attempts counted", e, "[offline] network attempts: 0")
    finish("t04_offline_guard", "T04 offline simulation blocks the network, and the app makes no network call", log, ok)

    # ---- T05 offline state survives restart (separate processes)
    log, ok = [], True
    S5 = os.path.join(tmp, "s5.json"); cli(S5, "init", PRACTICE)
    cli(S5, "confirm", "BOOKING-0022"); cli(S5, "cancel", "BOOKING-0013")
    h = sha(S5)
    c, o1, _ = cli(S5, "show", "BOOKING-0022"); c, o2, _ = cli(S5, "show", "BOOKING-0013")
    ok &= chk(log, "new process: BOOKING-0022 status", json.loads(o1)["status"], "pending")
    ok &= chk(log, "new process: BOOKING-0013 status", json.loads(o2)["status"], "cancelled")
    ok &= chk(log, "read-only commands do not change the file", sha(S5) == h, True)
    hist = BookingStore.load(S5).history
    ok &= chk(log, "history actions in order", [x["action"] for x in hist], ["init", "confirm", "cancel"])
    finish("t05_offline_restart", "T05 offline state survives a restart", log, ok)

    # ---- T06 invalid input table
    log, ok = [], True
    base = BookingStore.init_from_csv(str(TI / "simulated_bookings_SYNTHETIC.csv"), os.path.join(tmp, "s6.json"))
    h0 = sha(base.path)
    def csvfile(name, text, enc="utf-8"):
        p = os.path.join(tmp, name); open(p, "w", encoding=enc, newline="").write(text); return p
    H = "booking_id,service,slot,status,technician\n"
    init = lambda name, text: (lambda: BookingStore.init_from_csv(csvfile(name, text), os.path.join(tmp, name + ".json")))
    rows = [
        ("create: slot 25:61", lambda: base.create("BOOKING-0400", "Repair", "25:61", "Tech-C"), "InputError"),
        ("create: slot 9:00 (not HH:MM)", lambda: base.create("BOOKING-0400", "Repair", "9:00", "Tech-C"), "InputError"),
        ("create: empty booking_id", lambda: base.create("", "Repair", "10:30", "Tech-C"), "InputError"),
        ("create: duplicate booking_id", lambda: base.create("BOOKING-0101", "Repair", "10:30", "Tech-C"), "InputError"),
        ("create: lower-case id", lambda: base.create("booking-0400", "Repair", "10:30", "Tech-C"), "InputError"),
        ("create: id with a space inside", lambda: base.create("BOOKING 0400", "Repair", "10:30", "Tech-C"), "InputError"),
        ("create: unknown service", lambda: base.create("BOOKING-0400", "Plumbing", "10:30", "Tech-C"), "InputError"),
        ("create: empty technician", lambda: base.create("BOOKING-0400", "Repair", "10:30", ""), "MissingValueError"),
        ("create: whitespace-only service", lambda: base.create("BOOKING-0400", "   ", "10:30", "Tech-C"), "MissingValueError"),
        ("create: occupied slot, other spelling 'TECH-B '", lambda: base.create("BOOKING-0400", "Repair", "14:00", "TECH-B "), "SlotOccupiedError"),
        ("confirm: unknown booking id", lambda: base.confirm("BOOKING-9999"), "NotFoundError"),
        ("complete: booking that is still open", lambda: base.complete("BOOKING-0101"), "InvalidTransitionError"),
        ("cancel: closed booking", lambda: base.cancel("BOOKING-0106"), "InvalidTransitionError"),
        ("init: status 'Open' (capital)", init("a.csv", H + "BOOKING-0500,Repair,09:00,Open,Tech-A\n"), "InputError"),
        ("init: status 'reopened'", lambda: BookingStore.init_from_csv(str(TI / "invalid_status.csv"), os.path.join(tmp, "b.json")), "InputError"),
        ("init: slot 25:61", lambda: BookingStore.init_from_csv(str(TI / "bad_slot.csv"), os.path.join(tmp, "c.json")), "InputError"),
        ("init: duplicate ids", init("d.csv", H + "BOOKING-0501,Repair,09:00,open,Tech-A\nBOOKING-0501,Repair,10:30,open,Tech-A\n"), "InputError"),
        ("init: wrong header", init("e.csv", "id,service,slot,status,technician\nBOOKING-0502,Repair,09:00,open,Tech-A\n"), "InputError"),
        ("init: extra column", init("f.csv", H.strip() + ",notes\nBOOKING-0503,Repair,09:00,open,Tech-A,x\n"), "InputError"),
        ("init: row with missing columns", init("g.csv", H + "BOOKING-0504,Repair,09:00\n"), "InputError"),
        ("init: unknown service", init("h.csv", H + "BOOKING-0505,Plumbing,09:00,open,Tech-A\n"), "InputError"),
        ("init: id with a space", init("i.csv", H + "BOOKING 0506,Repair,09:00,open,Tech-A\n"), "InputError"),
    ]
    for label, fn, want in rows:
        got = err(fn).split(":")[0]
        ok &= chk(log, label, got, want)
    ok &= chk(log, "state file unchanged after all rejected create/confirm/cancel", sha(base.path) == h0, True)
    ok &= chk(log, "number of bookings still 8", len(BookingStore.load(base.path).bookings), 8)
    ok &= chk(log, "BOM (Excel) CSV is accepted", len(BookingStore.init_from_csv(csvfile("bom.csv", open(PRACTICE, encoding="utf-8").read(), "utf-8-sig"), os.path.join(tmp, "bom.json")).bookings), 24)
    finish("t06_invalid_input", "T06 invalid input (22 cases)", log, ok)

    # ---- T07 corrupted / wrong state files
    log, ok = [], True
    good = '{"bookings": {"B1": {"booking_id":"B1","service":"Repair","slot":"09:00","status":"%s","technician":"Tech-A"}}, "history": []}'
    cases = [("empty (0 bytes)", ""), ("cut off JSON", '{"bookings": {'), ("a list", "[]"), ("bookings is null", '{"bookings": null, "history": []}'),
             ("unknown status", good % "weird"), ("record id differs from its key", good.replace('"booking_id":"B1"', '"booking_id":"OTHER"') % "open"),
             ("missing 'history'", '{"bookings": {}}')]
    for label, text in cases:
        p = os.path.join(tmp, "x.json"); open(p, "w").write(text)
        got = err(lambda: BookingStore.load(p)).split(" (")[0]
        ok &= chk(log, f"{label}: rejected", got, "StateFileError: state file is corrupted")
        ok &= chk(log, f"{label}: file not overwritten", open(p).read(), text)
    finish("t07_corrupted_state", "T07 corrupted or wrong state files are reported and never overwritten", log, ok)

    # ---- T08 simulated bookings scenario
    log, ok = [], True
    st = BookingStore.init_from_csv(str(TI / "simulated_bookings_SYNTHETIC.csv"), os.path.join(tmp, "s8.json"))
    ok &= chk(log, "8 simulated bookings loaded, counts", st.counts(), {"open": 5, "pending": 2, "closed": 1, "cancelled": 0})
    ok &= chk(log, "confirm 0101 (Tech-A 09:00 held by 0102)", err(lambda: st.confirm("BOOKING-0101")).split(":")[0], "SlotOccupiedError")
    ok &= chk(log, "confirm 0103 (Tech-B 10:30 free)", st.confirm("BOOKING-0103")["status"], "pending")
    ok &= chk(log, "confirm 0105 (Tech-B 14:00 held by 0104)", err(lambda: st.confirm("BOOKING-0105")).split(":")[0], "SlotOccupiedError")
    ok &= chk(log, "confirm 0108 (technician missing)", err(lambda: st.confirm("BOOKING-0108")).split(":")[0], "MissingValueError")
    ok &= chk(log, "confirm 0107 (Tech-C 10:30 free)", st.confirm("BOOKING-0107")["status"], "pending")
    st.cancel("BOOKING-0104")
    ok &= chk(log, "confirm 0105 after 0104 is cancelled", st.confirm("BOOKING-0105")["status"], "pending")
    ok &= chk(log, "final counts", st.counts(), {"open": 2, "pending": 4, "closed": 1, "cancelled": 1})
    ok &= chk(log, "reloaded file equals memory", BookingStore.load(st.path).bookings == st.bookings, True)
    finish("t08_simulated_bookings", "T08 simulated bookings scenario", log, ok)

CUR_TMP[0] = None
# ---- T09 defect regression: before (Task 03 version) vs after (version 2)
log, ok = [], True
def probe(path):
    r = subprocess.run([sys.executable, "tools/probe_defects.py", path], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip().splitlines()[-1]
ok &= chk(log, "Task 03 version (baseline/)", probe("baseline/booking_state_task03.py"), "SUMMARY: 11 defect(s) in 11 probes")
ok &= chk(log, "version 2 (booking_state.py)", probe("booking_state.py"), "SUMMARY: 0 defect(s) in 11 probes")
finish("t09_defect_regression", "T09 defects found by QA: before and after the fix", log, ok)

print("SUMMARY")
for k, v in results.items():
    print(f"  {k:<26} {'PASS' if v else 'FAIL'}  ({totals[k]} checks)")
print(f"  TOTAL: {sum(results.values())}/{len(results)} tests passed, {sum(totals.values())} checks")
(EV / "qa_summary.txt").write_text("\n".join(f"{k}\t{'PASS' if v else 'FAIL'}\t{totals[k]} checks" for k, v in results.items()) + "\n")
sys.exit(0 if all(results.values()) else 1)
