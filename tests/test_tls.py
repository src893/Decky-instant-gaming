import ssl
from pathlib import Path

from decky_ig.infrastructure.tls import build_context


def _assert_verifying(context: ssl.SSLContext) -> None:
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname


def test_default_context_keeps_verification() -> None:
    _assert_verifying(build_context())


def test_unusable_bundles_fall_back_without_disabling_verification(
    tmp_path: Path,
) -> None:
    broken = tmp_path / "broken.pem"
    broken.write_text("not a certificate", encoding="utf-8")
    _assert_verifying(build_context([broken, tmp_path / "missing.pem"]))
