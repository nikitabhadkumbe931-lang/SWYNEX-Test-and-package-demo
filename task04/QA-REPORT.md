# QA report - booking state (Task 04)

**Scope:** offline state and invalid input for `booking_state.py`, using the practice data and simulated (synthetic) bookings.
**Result:** 9 of 9 tests passed (79 checks). QA found **6 defects** in the Task 03 version; all are fixed in version 2 and re-tested.

## Method
1. Read the Task 03 code and the data dictionary and listed risky inputs: wrong spelling or spacing, wrong formats, empty values, damaged files.
2. Ran 11 "probe" inputs against the Task 03 version (`evidence/defects_before.txt`). **11 of 11 behaved wrongly.**
3. Fixed the code (version 2) and ran the same probes again (`evidence/defects_after.txt`): 0 defects.
4. Wrote the automated tests (`tests/qa_tests.py`) and ran the original 8 Task 03 tests on version 2 to check nothing broke (8 passed).
5. Ran the demo on simulated bookings.

## Results
| ID | What was tested | Checks | Result |
|---|---|---|---|
| T01 | Normal input, offline, new process per command | 8 | PASS |
| T02 | Empty and missing input | 10 | PASS |
| T03 | Occupied slot, invalid transition | 5 | PASS |
| T04 | Offline simulation really blocks the network | 2 | PASS |
| T05 | Offline state survives restart | 4 | PASS |
| T06 | 22 invalid inputs, nothing changes | 25 | PASS |
| T07 | 7 bad state files, never overwritten | 14 | PASS |
| T08 | Simulated bookings scenario | 9 | PASS |
| T09 | Defect regression before/after | 2 | PASS |

## Defects found
| ID | Problem in the Task 03 version | Severity | Fix in version 2 |
|---|---|---|---|
| D1 | `Tech-A `, `tech-a` or ` Tech-A ` was treated as a different technician, so the **occupied-slot rule could be bypassed** (3 probes) | High | Technician compared ignoring spaces and upper/lower case |
| D2 | A CSV saved from Excel (with a BOM) was rejected as "unexpected header" | Low | File read with `utf-8-sig` |
| D3 | Booking ids with spaces, or in lower case (`booking-9007`), were accepted (3 probes) | Medium | No spaces allowed; new ids must look like `BOOKING-0001`; spaces typed around an id are removed |
| D4 | Unknown services such as `Plumbing` were accepted (2 probes) | Medium | Only Installation, Repair, Consultation are accepted |
| D5 | A CSV row with missing columns gave a confusing message (`status 'None'...`) | Low | Clear message: "row has missing or extra columns" |
| D6 | A state file whose record id did not match its key was loaded | Medium | Reported as a corrupted state file |

## Not fixed / open points
- The practice data contains an existing double booking (Tech-B 09:00, six pending bookings). It is reported by the `conflicts` command and left unchanged on purpose, because the task says not to silently change values.
- No test of real network loss, syncing or two devices, because the app has no server or sync (see README, limitations).
- No test of two programs writing the state file at the same time.
