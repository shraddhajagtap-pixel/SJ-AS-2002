import subprocess
import time
import platform
import sys
from pathlib import Path

error_occurred = False

# Paths
venv_python = "/home/pc/myenv/bin/python"  # Linux / Mac
windows_python = sys.executable             # Windows venv python

scripts = ["scraping.py", "finalisation.py"]

try:
    for script in scripts:
        print(f"\n▶ Running {script} ...")

        if platform.system() == "Windows":
           subprocess.run(
                ["python", script],
                check=True
            )
        time.sleep(2)  # optional pause between steps

except Exception as e:
    print(f"Unexpected error: {e}")
    error_occurred = True

if not error_occurred:
    print("\n🎉 All scripts executed successfully!")

