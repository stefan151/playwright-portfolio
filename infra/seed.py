import re
import subprocess
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parents[1]


def main() -> None:
    """Create the test organizer and save its token for pytest."""
    try:
        result = subprocess.run(
            [
                "docker", "compose", "exec", "-T", "-e", "AUTOMIGRATE=skip", "pretix",
                "pretix", "shell", "--verbosity", "0", "--command",
                "exec(open('/portfolio/bootstrap.py', encoding='utf-8').read())",
            ],
            cwd=PROJECT_DIR,
            check=True,
            capture_output=True,
            text=True,
            timeout=60,
        )
    except FileNotFoundError:
        raise SystemExit("Docker Compose is required to seed the local pretix container.") from None
    except subprocess.CalledProcessError as error:
        raise SystemExit(f"pretix bootstrap failed.\n{error.stderr.strip()}") from None
    except subprocess.TimeoutExpired:
        raise SystemExit("pretix took too long to create the test organizer.") from None

    token = result.stdout.strip()
    if not re.fullmatch(r"[a-z0-9]{64}", token):
        raise SystemExit("pretix bootstrap did not return a valid team token.")
    (PROJECT_DIR / ".pretix-token").write_text(token + "\n", encoding="ascii")
    print("Seeded the test organizer and saved its token to .pretix-token.")


if __name__ == "__main__":
    main()
