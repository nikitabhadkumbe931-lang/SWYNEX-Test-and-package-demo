"""Demo: runs a scripted offline scenario on simulated bookings and prints a readable transcript.
Every step is a NEW process (a real restart) with the network blocked.  Usage: python demo.py"""
import os, subprocess, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join("output", "demo_state.json")
SIM = os.path.join("test_inputs", "simulated_bookings_SYNTHETIC.csv")

def step(title, *args):
    print(f"\n--- {title}")
    print("$ python booking_state.py " + " ".join(args))
    r = subprocess.run([sys.executable, os.path.join("tools", "offline_run.py"), "--state", STATE, *args],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    print((r.stdout + r.stderr.replace("[offline] network attempts", "(offline check) network attempts")).rstrip())
    return r.returncode

print("DEMO - booking state, offline, simulated (synthetic) bookings")
step("1. Load the 8 simulated bookings (no network)", "init", SIM)
step("2. Status counts", "summary")
step("3. Existing double bookings", "conflicts")
step("4. Confirm a booking whose slot is FREE (Tech-B 10:30)", "confirm", "BOOKING-0103")
step("5. Confirm a booking whose slot is OCCUPIED (Tech-B 14:00 held by 0104)", "confirm", "BOOKING-0105")
step("6. Invalid input: slot 25:61", "create", "BOOKING-0109", "Repair", "25:61", "Tech-C")
step("7. Invalid input: technician with different spelling 'tech-b ' at an occupied slot", "create", "BOOKING-0110", "Repair", "14:00", "tech-b ")
step("8. Invalid input: unknown service", "create", "BOOKING-0111", "Plumbing", "10:30", "Tech-C")
step("9. Missing technician: BOOKING-0108 cannot be confirmed", "confirm", "BOOKING-0108")
step("10. After a restart the saved state is still there", "show", "BOOKING-0103")
step("11. Cancel BOOKING-0104 (frees Tech-B 14:00)", "cancel", "BOOKING-0104")
step("12. Now BOOKING-0105 can be confirmed", "confirm", "BOOKING-0105")
step("13. Final status counts", "summary")
print("\nDEMO FINISHED")
