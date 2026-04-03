"""
Smoke test for OTP authentication.

Tests:
  1. Unknown email domain → rejected
  2. Known email → OTP sent → verify with correct OTP → success
  3. Verify with wrong OTP → rejected
  4. Verify after expiry → rejected (uses a monkey-patched short expiry)

Usage:
    python tests/test_auth.py --email john@acme.com
"""
import sys
import time
import argparse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import auth


def test_unknown_domain():
    result = auth.send_otp("user@unknown-company.com")
    assert not result["success"], "Should reject unknown domain"
    print("[PASS] Unknown domain rejected")


def test_wrong_otp(email: str):
    auth.send_otp(email)
    result = auth.verify_otp(email, "000000")
    assert not result["success"], "Should reject wrong OTP"
    print("[PASS] Wrong OTP rejected")


def test_expired_otp(email: str):
    # Temporarily shrink expiry to 1 second
    original = auth.settings.otp_expiry_seconds
    auth.settings.otp_expiry_seconds = 1
    auth.send_otp(email)
    time.sleep(2)
    result = auth.verify_otp(email, auth._otp_store.get(email, {}).get("otp", ""))
    auth.settings.otp_expiry_seconds = original
    assert not result["success"], "Should reject expired OTP"
    print("[PASS] Expired OTP rejected")


def test_real_send_and_verify(email: str):
    print(f"\nSending OTP to {email} ...")
    result = auth.send_otp(email)
    if not result["success"]:
        print(f"[FAIL] send_otp failed: {result['error']}")
        return

    print(f"  → Client: {result['client_name']} ({result['client_id']})")
    otp = input("Enter the OTP you received: ").strip()

    verify = auth.verify_otp(email, otp)
    if verify["success"]:
        print(f"[PASS] OTP verified — logged in as {verify['client_name']}")
    else:
        print(f"[FAIL] {verify['error']}")


def main():
    parser = argparse.ArgumentParser(description="Test OTP auth")
    parser.add_argument("--email", required=True, help="A valid client email (e.g. john@acme.com)")
    args = parser.parse_args()

    print("=== Auth Tests ===\n")
    test_unknown_domain()
    test_wrong_otp(args.email)
    test_expired_otp(args.email)
    test_real_send_and_verify(args.email)


if __name__ == "__main__":
    main()
