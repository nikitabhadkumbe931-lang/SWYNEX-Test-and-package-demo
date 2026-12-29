"""Runs the same tricky inputs against a booking_state module and prints a verdict per input.
Usage: python tools/probe_defects.py <path-to-booking_state.py>
Used to produce the before (Task 03 version) and after (version 2) evidence for QA-REPORT.md."""
import importlib.util, os, sys, tempfile

path = os.path.abspath(sys.argv[1])
spec = importlib.util.spec_from_file_location("bs", path); b = importlib.util.module_from_spec(spec); spec.loader.exec_module(b)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRACTICE = os.path.join(ROOT, "input", "practice-data.csv")
tmp = tempfile.mkdtemp()
rows = []

def w(name, text, enc="utf-8"):
    p = os.path.join(tmp, name); open(p, "w", encoding=enc, newline="").write(text); return p

def probe(defect, label, expect, fn, msg=None):
    """msg: text the rejection message must contain (checks the message is clear, not only that it was rejected)."""
    try:
        fn(); got = "ACCEPTED"
    except b.BookingError as e:
        got = "REJECTED"
        if msg and msg not in str(e):
            got = "REJECTED (unclear message)"
    verdict = "OK    " if got == expect else "DEFECT"
    rows.append(f"{verdict} {defect:<3} {label:<58} expected={expect:<8} observed={got}")

H = "booking_id,service,slot,status,technician\n"
s = b.BookingStore.init_from_csv(PRACTICE, os.path.join(tmp, "s.json"))
probe("D1", "create 'Tech-A ' (trailing space) at occupied slot", "REJECTED", lambda: s.create("BOOKING-9001", "Repair", "14:00", "Tech-A "))
probe("D1", "create 'tech-a' (lower case) at occupied slot", "REJECTED", lambda: s.create("BOOKING-9002", "Repair", "14:00", "tech-a"))
sp = b.BookingStore.init_from_csv(w("sp.csv", H + "BOOKING-9101,Repair,09:00,open, Tech-A \nBOOKING-9102,Repair,09:00,pending,Tech-A\n"), os.path.join(tmp, "sp.json"))
probe("D1", "confirm ' Tech-A ' while 'Tech-A' holds the same slot", "REJECTED", lambda: sp.confirm("BOOKING-9101"))
probe("D2", "init from CSV saved with a BOM (Excel style)", "ACCEPTED", lambda: b.BookingStore.init_from_csv(w("bom.csv", open(PRACTICE).read(), "utf-8-sig"), os.path.join(tmp, "bom.json")))
probe("D3", "create id with a space inside 'BOOKING-9006 x'", "REJECTED", lambda: s.create("BOOKING-9006 x", "Repair", "10:30", "Tech-C"))
probe("D3", "create lower-case id 'booking-9007'", "REJECTED", lambda: s.create("booking-9007", "Repair", "10:30", "Tech-C"))
probe("D3", "init CSV with id containing a space", "REJECTED", lambda: b.BookingStore.init_from_csv(w("id.csv", H + "BOOKING 9300,Repair,09:00,open,Tech-A\n"), os.path.join(tmp, "id.json")))
probe("D4", "create unknown service 'Plumbing'", "REJECTED", lambda: s.create("BOOKING-9003", "Plumbing", "10:30", "Tech-C"))
probe("D4", "init CSV with unknown service 'Plumbing'", "REJECTED", lambda: b.BookingStore.init_from_csv(w("svc.csv", H + "BOOKING-9301,Plumbing,09:00,open,Tech-A\n"), os.path.join(tmp, "svc.json")))
probe("D5", "init CSV row with missing columns (clear message)", "REJECTED", lambda: b.BookingStore.init_from_csv(w("short.csv", H + "BOOKING-9302,Repair,09:00\n"), os.path.join(tmp, "short.json")), msg="missing or extra columns")
probe("D6", "load state file whose record id differs from its key", "REJECTED", lambda: (open(w("km.json", '{"bookings": {"B1": {"booking_id":"OTHER","service":"Repair","slot":"09:00","status":"open","technician":"Tech-A"}}, "history": []}')), b.BookingStore.load(os.path.join(tmp, "km.json"))))
print(f"Probe of: {os.path.relpath(path, ROOT)}")
print("\n".join(rows))
print(f"SUMMARY: {sum(r.startswith('DEFECT') for r in rows)} defect(s) in {len(rows)} probes")
