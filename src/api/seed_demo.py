"""Fill a running app with a demo library: ``python -m src.api.seed_demo`` (DD-106).

Run it on the laptop after ``docker compose up``. It signs in as a demo user and uploads each PDF
through the normal API, so the library is built by the same ingestion path as a real upload.
Uploading a PDF that is already there is safe: the server de-duplicates by content.
"""

import argparse
import os
import sys
import time
from pathlib import Path

import httpx

from .auth import CSRF_COOKIE, SESSION_COOKIE

DEFAULT_PDF_DIR = Path("benchmark-final/documents")


def sign_in(client: httpx.Client, email: str, password: str) -> dict[str, str]:
    """Register (an existing account is fine), log in, and return the headers later calls need."""
    credentials = {"email": email, "password": password}
    if client.post("/auth/register", json=credentials).status_code not in {201, 409}:
        sys.exit("Could not register the demo user.")
    login = client.post("/auth/login", json=credentials)
    login.raise_for_status()
    # The cookies are Secure, so the client would not send them over plain http: pass them by hand.
    cookies = login.cookies
    return {
        "Cookie": f"{SESSION_COOKIE}={cookies[SESSION_COOKIE]}; {CSRF_COOKIE}={cookies[CSRF_COOKIE]}",
        "X-CSRF-Token": login.json()["csrf_token"],
    }


def upload(client: httpx.Client, headers: dict[str, str], pdf: Path, timeout_s: float) -> str:
    """Upload one PDF and wait for its job. Returns the final job status."""
    response = client.post(
        "/documents", params={"filename": pdf.name}, content=pdf.read_bytes(),
        headers={**headers, "Content-Type": "application/pdf"},
    )
    response.raise_for_status()
    job_url = f"/jobs/{response.json()['job_id']}"
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        job = client.get(job_url, headers=headers).json()
        if job["status"] in {"succeeded", "failed"}:
            return job["status"] if job["status"] == "succeeded" else f"failed ({job['error_code']})"
        time.sleep(2)
    return "timed out"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--email", default="demo@example.com")
    parser.add_argument("--pdf-dir", type=Path, default=DEFAULT_PDF_DIR)
    parser.add_argument("--timeout", type=float, default=1800, help="Seconds to wait for each PDF.")
    args = parser.parse_args(argv)
    # The password stays out of the shell history and the process list.
    password = os.environ.get("DEMO_PASSWORD") or sys.exit("Set DEMO_PASSWORD (12 characters or more).")
    pdfs = sorted(args.pdf_dir.glob("*.pdf")) or sys.exit(f"No PDFs in {args.pdf_dir}.")
    failed = 0
    with httpx.Client(base_url=args.url, timeout=60) as client:
        headers = sign_in(client, args.email, password)
        for pdf in pdfs:
            outcome = upload(client, headers, pdf, args.timeout)
            failed += outcome != "succeeded"
            print(f"{pdf.name}: {outcome}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
