from pathlib import Path
import runpy

source = Path(__file__).resolve().parents[1] / "rounds/round-03/test_public.py"
globals().update({name: value for name, value in runpy.run_path(str(source)).items() if name.startswith("test_")})
