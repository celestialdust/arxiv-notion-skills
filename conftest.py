"""Add skill script directories to sys.path for test imports."""

import sys
from pathlib import Path

root = Path(__file__).parent
for skill_dir in ["start-my-day", "paper-analyze", "extract-paper-images"]:
    scripts_path = str(root / skill_dir / "scripts")
    if scripts_path not in sys.path:
        sys.path.insert(0, scripts_path)
