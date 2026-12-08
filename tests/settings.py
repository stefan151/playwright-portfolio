import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True, repr=False)
class DemoAccounts:
    username: str
    locked_out_username: str
    password: str


def read_demo_accounts() -> DemoAccounts:
    """Use .env for local runs and keep values already set in the shell."""
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    names = ("SAUCEDEMO_USERNAME", "SAUCEDEMO_LOCKED_OUT_USERNAME", "SAUCEDEMO_PASSWORD")
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        raise ValueError(f"Set these in .env or export them first: {', '.join(missing)}")

    return DemoAccounts(*(os.environ[name] for name in names))
