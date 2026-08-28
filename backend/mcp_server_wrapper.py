import sys
import os
import traceback
import runpy

# Determine the paths
current_dir = os.path.dirname(os.path.abspath(__file__))
server_path = os.path.join(current_dir, "mcp_server.py")

try:
    # Run the server script as __main__ so the main block executes
    runpy.run_path(server_path, run_name="__main__")
except Exception as e:
    crash_log_path = os.path.join(os.path.dirname(current_dir), "mcp_server_crash.log")
    try:
        with open(crash_log_path, "w") as f:
            f.write("=== MCP SERVER SUBPROCESS CRASH ===\n")
            f.write(f"Timestamp: {os.popen('date').read().strip()}\n")
            f.write(f"Error during execution: {str(e)}\n\n")
            traceback.print_exc(file=f)
    except Exception as log_err:
        print(f"Failed to write to crash log: {log_err}", file=sys.stderr)
    sys.exit(1)
