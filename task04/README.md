# Task 04 - Test and package demo (Swynex App Development Internship)

All data is **synthetic** (fictional practice case). No credentials, real customers or production systems were used.

## What this package is
The **Demo and QA** for the booking state program built in Task 03:
- **Demo** (`demo.py`): a scripted run on simulated bookings, offline, with every step in a new process.
- **QA** (`tests/qa_tests.py`): 9 tests (79 checks) for offline state and invalid input, plus a **QA report** (`QA-REPORT.md`).
- **Version 2 of `booking_state.py`**: QA found 6 defects in the Task 03 version (11 failing probes). They are fixed and documented, and the original Task 03 tests still pass.

## What "offline state" means here
The app is fully local: state lives in a JSON file and the program never opens a network connection. To prove it, the test tools (`tools/offline.py`, `tools/offline_run.py`) **block and count every network call**. All tests and the demo run this way and report `network attempts: 0`. A control test shows the blocking really works. Because each command runs in a new process, the tests also show that the offline state survives a restart.

## Folder layout (original -> output workflow)
| Path | Purpose |
|---|---|
| `input/` | Original files from Swynex (practice-data.csv, data-dictionary.csv, mock-input.json), untouched |
| `output/working-copy.csv` | Separate working copy of the input (no values changed) |
| `booking_state.py` | **Version 2** of the state program (Task 03 + QA fixes) |
| `baseline/booking_state_task03.py` | Task 03 version, kept so the defects can be reproduced |
| `demo.py`, `run_demo.bat` | The demo |
| `tests/qa_tests.py`, `run_qa.bat` | The QA tests |
| `tools/` | Offline (network blocking) tools, defect probe, Task 03 regression runner |
| `test_inputs/` | Synthetic inputs: 8 simulated bookings (`simulated_bookings_SYNTHETIC.csv`) and invalid files |
| `output/validation-template.csv` | Completed validation log (T01-T09) |
| `output/demo_state.json` | State file after the demo |
| `evidence/` | Logs of every test, the demo transcript, before/after defect results |
| `QA-REPORT.md` | QA report: results, defects, limitations |

## How to run (Python 3, standard library only)
```
python demo.py                          # the demo (or double-click run_demo.bat)
python tests/qa_tests.py                # all QA tests (or double-click run_qa.bat)
python tools/probe_defects.py baseline/booking_state_task03.py   # 11 defects in the Task 03 version
python tools/probe_defects.py booking_state.py                   # 0 defects in version 2
python tools/run_task03_regression.py   # original Task 03 tests against version 2
```
You can also use the program directly, for example `python booking_state.py init input/practice-data.csv`.

## Validation summary
T01-T03 are the required cases (normal, empty/missing, constraint violation); T04-T09 are extra.

| ID | Case | Result |
|---|---|---|
| T01 | Normal input, offline, new process per command | PASS |
| T02 | Missing or empty input | PASS |
| T03 | Occupied slot and invalid transition rejected | PASS |
| T04 | Offline simulation blocks the network; app makes no call | PASS |
| T05 | Offline state survives restart | PASS |
| T06 | 22 invalid inputs rejected, nothing changed | PASS |
| T07 | 7 kinds of bad state file reported, never overwritten | PASS |
| T08 | Simulated bookings scenario | PASS |
| T09 | Defects before/after fix, Task 03 tests still pass | PASS |

Expected vs observed values and evidence files are in `output/validation-template.csv`.

## Defects found and fixed (details in QA-REPORT.md)
D1 technician spelling bypassed the occupied-slot rule (High); D2 Excel (BOM) CSV rejected; D3 bad booking ids accepted; D4 unknown service accepted; D5 unclear message for rows with missing columns; D6 state file with a mismatched id accepted.

## Assumptions and limitations
- "Offline" is simulated by blocking network calls inside Python. It does not test a flaky connection, syncing with a server, or conflicts between two devices; this app has no server or sync.
- The program is single-user and stores state in one JSON file; it is not safe for several programs writing at once.
- Allowed services (Installation, Repair, Consultation) and the id format (BOOKING-0001) come from the practice data and data dictionary example. The dictionary calls them "fictional practice values", so these are assumptions.
- Whitespace and letter case are ignored only when **comparing** technicians. Values loaded from a CSV are stored exactly as given; values typed into `create` have surrounding spaces removed.
- The existing double booking in the practice data (six pending bookings for Tech-B at 09:00) is reported, not changed.
- Tested with Python 3 on one machine; no other Python versions or operating systems were tested.
