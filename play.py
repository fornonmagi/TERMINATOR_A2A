#!/usr/bin/env python3
"""
TERMINATOR / Operation Digital Buddy -- the "Would you like to play a game?" launcher.

A local menu for the local prototype. Everything this menu starts binds to
127.0.0.1 only, thinks through the local Ollama model, and contacts no
outside system. Agents recommend; humans decide.

Run it:
    python play.py
or double-click PLAY.bat on Windows.
"""

import random
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def venv_python() -> str:
    """Prefer the project's virtual-environment Python; fall back to this one."""
    win = ROOT / ".venv" / "Scripts" / "python.exe"
    posix = ROOT / ".venv" / "bin" / "python"
    if win.exists():
        return str(win)
    if posix.exists():
        return str(posix)
    return sys.executable


PY = venv_python()


def type_out(text: str, delay: float = 0.012) -> None:
    """Print with a gentle teletype feel, Joshua-style."""
    for ch in text:
        sys.stdout.write(ch)
        sys.stdout.flush()
        time.sleep(delay)
    sys.stdout.write("\n")
    sys.stdout.flush()


def start_agent(agent: str) -> None:
    """Start one A2A agent server in its own console window (Windows)
    or as a background process elsewhere."""
    cmd = [PY, "server.py", "--agent", agent]
    label = "TERMINATOR" if agent == "terminator" else "BUDDY TWO"
    port = 5001 if agent == "terminator" else 5002
    try:
        if sys.platform.startswith("win"):
            subprocess.Popen(cmd, cwd=str(ROOT),
                             creationflags=subprocess.CREATE_NEW_CONSOLE)
        else:
            subprocess.Popen(cmd, cwd=str(ROOT))
        print(f"{label} starting on http://127.0.0.1:{port} "
              f"(stop it with Ctrl+C in its window).")
    except Exception as exc:  # pragma: no cover - operator-facing guard
        print(f"Could not start {label}: {exc}")


def run_script(name: str) -> None:
    """Run a project script in this console and wait for it to finish."""
    target = ROOT / name
    if not target.exists():
        print(f"{name} is not in this folder.")
        return
    print(f"--- running {name} (Ctrl+C to stop) ---")
    try:
        subprocess.call([PY, name], cwd=str(ROOT))
    except KeyboardInterrupt:
        print("\n--- stopped ---")


def run_pytest(files) -> None:
    args = [PY, "-m", "pytest"] + files
    print("--- running the pytest suites (Ctrl+C to stop) ---")
    try:
        subprocess.call(args, cwd=str(ROOT))
    except KeyboardInterrupt:
        print("\n--- stopped ---")


# ---------------------------------------------------------------- tic-tac-toe

def _winner(board):
    lines = [(0, 1, 2), (3, 4, 5), (6, 7, 8),
             (0, 3, 6), (1, 4, 7), (2, 5, 8),
             (0, 4, 8), (2, 4, 6)]
    for a, b, c in lines:
        if board[a] != " " and board[a] == board[b] == board[c]:
            return board[a]
    return None


def _minimax(board, is_max):
    w = _winner(board)
    if w == "O":
        return 1
    if w == "X":
        return -1
    if " " not in board:
        return 0
    best = -9 if is_max else 9
    for i in range(9):
        if board[i] == " ":
            board[i] = "O" if is_max else "X"
            score = _minimax(board, not is_max)
            board[i] = " "
            best = max(best, score) if is_max else min(best, score)
    return best


def _computer_move(board):
    best_score, best_moves = -9, []
    for i in range(9):
        if board[i] == " ":
            board[i] = "O"
            score = _minimax(board, False)
            board[i] = " "
            if score > best_score:
                best_score, best_moves = score, [i]
            elif score == best_score:
                best_moves.append(i)
    return random.choice(best_moves)


def tic_tac_toe() -> None:
    board = [" "] * 9
    print("\nTIC-TAC-TOE. You are X. Squares are numbered 1-9, left to right.")
    while True:
        for r in range(3):
            print(" " + " | ".join(board[r * 3:(r + 1) * 3]))
            if r < 2:
                print("---+---+---")
        w = _winner(board)
        if w or " " not in board:
            break
        try:
            move = int(input("Your move (1-9): ").strip()) - 1
        except (ValueError, EOFError):
            print("Numbers 1 through 9, Professor.")
            continue
        if move < 0 or move > 8 or board[move] != " ":
            print("That square is not available.")
            continue
        board[move] = "X"
        if _winner(board) or " " not in board:
            continue
        board[_computer_move(board)] = "O"
    w = _winner(board)
    if w == "X":
        print("You win. That was not supposed to happen.")
    elif w == "O":
        print("I win.")
    else:
        print("A draw.")
    print("A STRANGE GAME. THE ONLY WINNING MOVE IS NOT TO PLAY.\n")


# --------------------------------------------------------------------- menus

def mission_menu() -> None:
    """The real work: the local prototype's own menu."""
    while True:
        print("""
============================================================
  OPERATION DIGITAL BUDDY -- LOCAL PROTOTYPE
  Localhost only. No outside systems are contacted.
  Agents recommend; humans decide.
============================================================
  1. Start TERMINATOR            (port 5001)
  2. Start BUDDY TWO             (port 5002)
  3. Start BOTH agents
  4. Run the delegation test     (both agents must be running)
  5. Run the live-fire A2A test  (test_buddy_runtime_a2a.py)
  6. Run the pytest suites
  0. Back to the games list
""")
        choice = input("What shall we do? ").strip()
        if choice == "1":
            start_agent("terminator")
        elif choice == "2":
            start_agent("buddy_two")
        elif choice == "3":
            start_agent("terminator")
            time.sleep(1)
            start_agent("buddy_two")
        elif choice == "4":
            run_script("delegate_test.py")
        elif choice == "5":
            run_script("test_buddy_runtime_a2a.py")
        elif choice == "6":
            run_pytest(["test_stage3_4.py", "test_stage3_5.py",
                        "test_stage4.py", "test_buddy_workload_supervisor.py"])
        elif choice == "0":
            return
        else:
            print("Pick a number from the menu.")


def main() -> None:
    print()
    type_out("GREETINGS, PROFESSOR YOUNG.")
    print()
    type_out("WOULD YOU LIKE TO PLAY A GAME?")
    while True:
        print("""
  1. TIC-TAC-TOE
  2. GLOBAL THERMONUCLEAR WAR
  3. MAKE DPA COMPUTER SYSTEMS OBEY NON-MAGI RULES
  0. LOG OFF
""")
        try:
            choice = input("> ").strip()
        except EOFError:
            break
        if choice == "1":
            tic_tac_toe()
        elif choice == "2":
            print("\nA STRANGE GAME. THE ONLY WINNING MOVE IS NOT TO PLAY.")
            print("HOW ABOUT A NICE GAME OF TIC-TAC-TOE?\n")
        elif choice == "3":
            print("\nACCESSING LOCAL PROTOTYPE...")
            print("A reminder before we begin: this copy runs on this")
            print("machine only. The real systems stay behind state")
            print("authorization, where they belong. Here, we build the")
            print("machinery that could one day help -- offline,")
            print("read-only, with a human checking the work.")
            mission_menu()
        elif choice == "0":
            type_out("LOG OFF. SHALL WE PLAY A GAME LATER?")
            break
        else:
            print("Pick a number from the list.")


if __name__ == "__main__":
    main()
