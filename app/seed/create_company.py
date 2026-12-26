# Path: seed/create_company.py
"""
Purpose:
    Creates a company account (signup is disabled in the web app).

Usage:
    python -m app.seed.create_company --email owner@example.com --name "My Shop"
    (the password is prompted when --password is omitted)
"""
from __future__ import annotations

import argparse
import asyncio
import getpass
import sys
from pathlib import Path


def _bootstrap_path() -> None:
    root = str(Path(__file__).resolve().parents[2])
    if root not in sys.path:
        sys.path.insert(0, root)


_bootstrap_path()

from sqlalchemy import select  # noqa: E402

from app.core.security import pwd_context  # noqa: E402
from app.db.db import SessionLocal, close_db_conn, init_db  # noqa: E402
from app.models import Company  # noqa: E402


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create a company account.")
    parser.add_argument("--email", help="Login email")
    parser.add_argument("--name", help="Company name")
    parser.add_argument("--address", default="", help="Company address")
    parser.add_argument("--password", help="Password (min 8 chars). Prompted when omitted.")
    return parser.parse_args()


def _read_input(args: argparse.Namespace) -> tuple[str, str, str]:
    email = (args.email or input("Email: ")).strip().lower()
    name = (args.name or input("Company name: ")).strip()
    password = args.password
    if not password:
        password = getpass.getpass("Password: ")
        if password != getpass.getpass("Confirm password: "):
            print("Passwords do not match.", file=sys.stderr)
            raise SystemExit(1)
    if len(password) < 8:
        print("Password must be at least 8 characters.", file=sys.stderr)
        raise SystemExit(1)
    return email, name, password


async def create_company(email: str, name: str, password: str, address: str = "") -> None:
    await init_db()
    async with SessionLocal() as session:
        if await session.scalar(select(Company.id).where(Company.email == email)):
            print(f"A company with email {email} already exists.", file=sys.stderr)
            raise SystemExit(1)
        company = Company(email=email, name=name, address=address, password=pwd_context.hash(password))
        session.add(company)
        await session.commit()
        print(f"Created company {name} <{email}> (id={company.id})")


async def _run(email: str, name: str, password: str, address: str) -> None:
    try:
        await create_company(email, name, password, address)
    finally:
        await close_db_conn()


def main() -> None:
    args = _parse_args()
    email, name, password = _read_input(args)
    asyncio.run(_run(email, name, password, args.address))


if __name__ == "__main__":
    main()
