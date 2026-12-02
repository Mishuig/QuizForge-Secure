"""
Build script for desktop version.
Creates standalone executable with PyInstaller.
"""

import subprocess
import sys
from pathlib import Path

def build():
    """Build desktop executable."""
    cmd = [
        sys.executable, "-m", "PyInstaller",
        "--name", "QuizForge-Secure",
        "--onefile",
        "--windowed",
        "--add-data", "core:core",
        "--hidden-import", "core.auth_flow",
        "--hidden-import", "core.db_schema",
        "--hidden-import", "core.mailer",
        "admin/main.py",
    ]
    
    print("Building desktop version...")
    result = subprocess.run(cmd, capture_output=True, text=True)
    
    if result.returncode == 0:
        print("✅ Build successful!")
        print(f"Output: dist/QuizForge-Secure")
    else:
        print("❌ Build failed:")
        print(result.stderr)
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(build())
