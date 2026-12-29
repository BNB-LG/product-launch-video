"""Exercise the same self-contained checks distributed with the skill."""

from pathlib import Path
import sys

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "skills" / "product-launch-video" / "checks")
)
from test_offline import StandaloneTests as StandaloneTests
