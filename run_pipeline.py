from __future__ import annotations

from pathlib import Path

from src.pipeline import PipelineConfig, run


def main() -> None:
    cfg = PipelineConfig()
    out_dir = Path("outputs")
    csv_path, report_path = run(cfg, out_dir=out_dir)
    print(f"Wrote {csv_path}")
    print(f"Wrote {report_path}")


if __name__ == "__main__":
    main()

