from pathlib import Path

import pytest

from checks.file_length import too_long


@pytest.mark.parametrize(("lines", "problems"), [(300, 0), (301, 1)])
def test_the_limit_is_300_lines(tmp_path: Path, lines: int, problems: int) -> None:
    (tmp_path / "sonder").mkdir()
    (tmp_path / "sonder/big.py").write_text("x = 1\n" * lines, encoding="utf-8")

    assert len(list(too_long(tmp_path))) == problems
