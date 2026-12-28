"""A late timer signal in a real child process."""
from pathlib import Path
import signal
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
from necroprobe.deadlines import OwnedRpcTimer


def pending():
    with OwnedRpcTimer() as timer:
        for _ in range(2):
            previous = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGALRM})
            with timer.deadline(1):
                signal.raise_signal(signal.SIGALRM)
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGALRM})
        signal.raise_signal(signal.SIGALRM)
    signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    print("pending_survived")
    return 0


if __name__ == "__main__":
    raise SystemExit(pending())
