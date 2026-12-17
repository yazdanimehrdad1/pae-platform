"""TOTP codes as authenticator apps compute them (RFC 6238 test vectors, SHA-1), and the one step
of clock drift the server accepts."""

from datetime import UTC, datetime, timedelta

from intelli_gateway.auth import totp

# RFC 6238 appendix B: the ASCII secret "12345678901234567890", in base32.
RFC_SECRET = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"


def at(unix_seconds: int) -> datetime:
    return datetime.fromtimestamp(unix_seconds, UTC)


class TestCodes:
    def test_rfc_6238_vectors_last_six_digits(self) -> None:
        for unix_seconds, expected in [
            (59, "287082"),
            (1111111109, "081804"),
            (2000000000, "279037"),
        ]:
            assert totp.code_at(RFC_SECRET, totp.time_step(at(unix_seconds))) == expected

    def test_a_new_secret_is_base32_without_padding_and_random(self) -> None:
        first, second = totp.new_secret(), totp.new_secret()
        assert first != second and "=" not in first and len(first) == 32

    def test_the_uri_names_the_issuer_and_account(self) -> None:
        uri = totp.provisioning_uri("ABC", "ana@example.com")
        assert uri.startswith("otpauth://totp/PlusDAS%3Aana%40example.com?secret=ABC")
        assert "issuer=PlusDAS" in uri and "period=30" in uri and "digits=6" in uri


class TestMatching:
    def test_now_and_one_step_either_side_match_further_does_not(self) -> None:
        now = at(1111111109)
        step = totp.time_step(now)
        for offset in (-1, 0, 1):
            code = totp.code_at(RFC_SECRET, step + offset)
            assert totp.matching_step(RFC_SECRET, code, now) == step + offset
        for offset in (-2, 2):
            code = totp.code_at(RFC_SECRET, step + offset)
            assert totp.matching_step(RFC_SECRET, code, now) is None

    def test_spaces_are_ignored_and_bad_input_never_matches(self) -> None:
        now = at(59)
        assert totp.matching_step(RFC_SECRET, "287 082", now) == totp.time_step(now)
        for typed in ("", "28708", "2870820", "abcdef", "28708x"):
            assert totp.matching_step(RFC_SECRET, typed, now) is None

    def test_a_code_expires_after_the_drift_window(self) -> None:
        now = at(1111111109)
        code = totp.code_at(RFC_SECRET, totp.time_step(now))
        assert totp.matching_step(RFC_SECRET, code, now + timedelta(seconds=60)) is None
