import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

DEMO_URL = "https://www.saucedemo.com"


def load_local_settings():
    """Keep shell and CI values ahead of settings in the local .env file."""
    load_dotenv(Path(__file__).resolve().parent / ".env")


@dataclass(frozen=True, repr=False)
class DemoAccounts:
    username: str
    locked_out_username: str
    password: str


def configured_demo_accounts():
    names = ("SAUCEDEMO_USERNAME", "SAUCEDEMO_LOCKED_OUT_USERNAME", "SAUCEDEMO_PASSWORD")
    values = [os.getenv(name, "") for name in names]
    if all(values):
        return DemoAccounts(*values)
    if any(values):
        missing = [name for name, value in zip(names, values, strict=True) if not value]
        raise ValueError(f"Set the remaining demo variables: {', '.join(missing)}")
    return None


@dataclass(frozen=True)
class Customer:
    first_name: str
    last_name: str
    postal_code: str

    @classmethod
    def from_env(cls):
        return cls(
            os.getenv("CHECKOUT_FIRST_NAME") or "Avery",
            os.getenv("CHECKOUT_LAST_NAME") or "Reed",
            os.getenv("CHECKOUT_POSTAL_CODE") or "12345",
        )
