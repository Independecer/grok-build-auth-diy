#!/usr/bin/env python3
"""Retry Build OAuth using the latest (or given) sso_output record — no re-register."""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(_ROOT))

try:
    from dotenv import load_dotenv

    load_dotenv(_ROOT / ".env")
except Exception:
    pass

from xconsole_client.xai_oauth import CLIPROXYAPI_GROK_BASE_URL, complete_build_oauth, default_cliproxyapi_auth_dir


def _latest_sso(path: Path) -> Path:
    files = sorted(path.glob("sso_*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not files:
        raise SystemExit(f"no sso_*.json under {path}")
    return files[0]


def main() -> None:
    p = argparse.ArgumentParser(description="Retry Grok Build OAuth from sso_output")
    p.add_argument("--sso-file", default="", help="path to sso_*.json (default: latest)")
    p.add_argument("--sso-dir", default=str(_ROOT / "sso_output"))
    p.add_argument("--cliproxyapi-auth-dir", default=str(default_cliproxyapi_auth_dir()))
    p.add_argument("--oauth-debug", action="store_true")
    p.add_argument("--no-oauth-protocol", action="store_true")
    p.add_argument("--oauth-interactive-fallback", action="store_true")
    p.add_argument("--oauth-headed", action="store_true")
    args = p.parse_args()

    sso_path = Path(args.sso_file) if args.sso_file else _latest_sso(Path(args.sso_dir))
    data = json.loads(sso_path.read_text(encoding="utf-8"))
    email = str(data.get("email") or "")
    password = str(data.get("password") or "")
    sso = str(data.get("sso") or "")
    if not email or not password:
        raise SystemExit(f"missing email/password in {sso_path}")

    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY") or ""
    yk = os.environ.get("YESCAPTCHA_API_KEY") or ""
    print(f"retry OAuth from {sso_path.name}")
    print(f"  email={email}")
    print(f"  auth-dir={args.cliproxyapi_auth_dir}")
    print(f"  proxy={proxy or '(none)'}")

    cookies = {"sso": sso} if sso else None
    result = complete_build_oauth(
        email,
        password,
        cliproxyapi_auth_dir=args.cliproxyapi_auth_dir,
        cliproxyapi_base_url=CLIPROXYAPI_GROK_BASE_URL,
        headless=not args.oauth_headed,
        timeout=180.0,
        proxy=proxy,
        interactive_fallback=args.oauth_interactive_fallback,
        yescaptcha_key=yk,
        protocol=not args.no_oauth_protocol,
        debug=args.oauth_debug,
        session_cookies=cookies,
    )
    print("OK")
    print(f"  access={result.access_token[:24]}...")
    print(f"  cliproxy={result.cliproxyapi_path}")
    print(f"  oauth_record={result.path}")


if __name__ == "__main__":
    main()
