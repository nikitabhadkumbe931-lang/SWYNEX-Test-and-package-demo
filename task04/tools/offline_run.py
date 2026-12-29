"""Run booking_state.py with the network blocked. Usage: python tools/offline_run.py [--state FILE] <command> ...
Prints the number of blocked network attempts to stderr when it finishes."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tools.offline import block_network
attempts = block_network()
import booking_state
code = booking_state.main(sys.argv[1:])
print(f"[offline] network attempts: {len(attempts)}", file=sys.stderr)
sys.exit(code)
