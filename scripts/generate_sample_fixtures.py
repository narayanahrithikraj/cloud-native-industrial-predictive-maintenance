"""Generate small synthetic NASA C-MAPSS FD001-format sample fixtures for unit tests."""

from __future__ import annotations

from pathlib import Path
import numpy as np


def write_fixtures(out_dir: Path, seed: int = 42) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)

    def make_lines(engine_cycles: dict[int, int]) -> list[str]:
        lines: list[str] = []
        for unit, max_c in engine_cycles.items():
            for c in range(1, max_c + 1):
                deg = c / float(max_c)
                op1 = round(float(rng.normal(0.0, 0.002)), 4)
                op2 = round(float(rng.normal(0.0, 0.0003)), 4)
                op3 = 100.0
                sensors = [
                    518.67,                                # s1 constant
                    642.0 + 1.8 * deg + rng.normal(0, 0.1),  # s2 degrading
                    1585.0 + 12.0 * deg + rng.normal(0, 0.8), # s3
                    1400.0 + 15.0 * deg + rng.normal(0, 1.0), # s4
                    14.62,                                 # s5 constant
                    21.61,                                 # s6 constant
                    554.0 - 1.5 * deg + rng.normal(0, 0.1), # s7
                    2388.0 + 0.3 * deg + rng.normal(0, 0.02), # s8
                    9050.0 + 25.0 * deg + rng.normal(0, 1.5), # s9
                    1.30,                                  # s10 constant
                    47.2 + 1.0 * deg + rng.normal(0, 0.05), # s11
                    521.8 - 1.2 * deg + rng.normal(0, 0.1), # s12
                    2388.0 + 0.25 * deg + rng.normal(0, 0.02), # s13
                    8135.0 + 18.0 * deg + rng.normal(0, 1.2), # s14
                    8.42 + 0.08 * deg + rng.normal(0, 0.005), # s15
                    0.03,                                  # s16 constant
                    392.0 + 3.5 * deg + rng.normal(0, 0.3), # s17
                    2388.0,                                # s18 constant
                    100.0,                                 # s19 constant
                    38.9 - 0.5 * deg + rng.normal(0, 0.04), # s20
                    23.3 - 0.3 * deg + rng.normal(0, 0.02), # s21
                ]
                s_str = " ".join(f"{val:.4f}" for val in sensors)
                lines.append(f"{unit} {c} {op1:.4f} {op2:.4f} {op3:.1f} {s_str}")
        return lines

    train_lines = make_lines({1: 40, 2: 50, 3: 35, 4: 45, 5: 55})
    test_lines = make_lines({1: 25, 2: 30})
    rul_lines = ["15", "20"]

    (out_dir / "sample_train_FD001.txt").write_text("\n".join(train_lines) + "\n", encoding="utf-8")
    (out_dir / "sample_test_FD001.txt").write_text("\n".join(test_lines) + "\n", encoding="utf-8")
    (out_dir / "sample_RUL_FD001.txt").write_text("\n".join(rul_lines) + "\n", encoding="utf-8")
    print(f"Wrote fixtures to {out_dir}")


if __name__ == "__main__":
    write_fixtures(Path("data/fixtures"))
