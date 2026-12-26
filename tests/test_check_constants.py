from pathlib import Path

import pytest
from tools import check_constants


def run(tmp_path: Path, source: str) -> int:
    file = tmp_path / "sample.py"
    file.write_text(source, encoding="utf-8")
    return check_constants.main([str(file)])


@pytest.mark.parametrize(
    "source",
    [
        "LIMIT = 30\n",
        "DELAY = timedelta(seconds=30)\n",
        "class A:\n    SIZE: int = 10**2\n",
        "x = 0\ny = -1\nz = True\n",
        "name = 'text'\n",
    ],
)
def test_accepts_named_or_trivial_literals(tmp_path: Path, source: str) -> None:
    assert run(tmp_path, source) == 0


@pytest.mark.parametrize(
    "source",
    [
        "x = 30\n",
        "def f():\n    return 2 * 3\n",
        "class A:\n    def m(self):\n        LOCAL = 5\n",
    ],
)
def test_rejects_unnamed_literals(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], source: str
) -> None:
    assert run(tmp_path, source) == 1
    assert "magic number" in capsys.readouterr().out


def test_walks_directories(tmp_path: Path) -> None:
    (tmp_path / "a.py").write_text("x = 7\n", encoding="utf-8")
    assert check_constants.main([str(tmp_path)]) == 1
