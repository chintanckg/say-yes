#!/usr/bin/env python3
import subprocess
import time


def click():
    """Click at the current mouse position."""
    subprocess.run(["cliclick", "c:."], capture_output=True, timeout=5)


def main():
    interval = 3
    print(f"Auto-clicker: clicking every {interval}s at mouse position.")
    print("Press Ctrl+C to stop.\n")

    try:
        while True:
            click()
            print(".", end="", flush=True)
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
