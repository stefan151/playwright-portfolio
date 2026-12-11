import argparse
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run pytest in Docker and copy its reports out.")
    parser.add_argument("--artifacts", type=Path, default=ROOT / "artifacts/docker")
    parser.add_argument("pytest_args", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    pytest_args = args.pytest_args
    if pytest_args[:1] == ["--"]:
        pytest_args = pytest_args[1:]

    name = f"portfolio-tests-{uuid4().hex[:10]}"
    destination = (args.artifacts / name).resolve()
    copy_status = 0
    try:
        test_status = subprocess.run(
            [
                "docker",
                "compose",
                "run",
                "--build",
                "--no-deps",
                "-T",
                "--name",
                name,
                "suite",
                *pytest_args,
            ],
            cwd=ROOT,
            check=False,
        ).returncode
    finally:
        exists = (
            subprocess.run(
                ["docker", "container", "inspect", name],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            ).returncode
            == 0
        )
        if exists:
            try:
                destination.mkdir(parents=True, exist_ok=True)
                copy_status = subprocess.run(
                    ["docker", "cp", f"{name}:/suite/artifacts/.", str(destination)],
                    check=False,
                ).returncode
                if copy_status == 0:
                    print(f"Reports saved to {destination}", flush=True)
            finally:
                subprocess.run(["docker", "rm", "-f", name], check=False, stdout=subprocess.DEVNULL)

    return test_status or copy_status


if __name__ == "__main__":
    sys.exit(main())
