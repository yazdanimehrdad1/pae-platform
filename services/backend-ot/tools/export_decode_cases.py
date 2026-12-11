"""Write backend-ot's decode test cases. Usage: python tools/export_decode_cases.py --output PATH

Run via `make contract` (../../contracts/modbus/backend-ot.decode-cases.json). See tools/decode_cases.py.
"""

import argparse
import sys
from pathlib import Path

SERVICE_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVICE_ROOT / "src"))
sys.path.insert(0, str(SERVICE_ROOT / "tools"))

from decode_cases import build_decode_cases, render_decode_cases  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8", newline="\n") as output_file:
        output_file.write(render_decode_cases())
    print(f"wrote {args.output} ({len(build_decode_cases().cases)} cases)")


if __name__ == "__main__":
    main()
