import sys
import shutil
import os
import subprocess
import shlex

try:
    import readline
except ImportError:
    readline = None

Builtins = ["echo", "type", "exit", "pwd", "cd", "history"]
Builtins_Completions = ["echo", "exit"]

history = []
history_written = 0

def get_path_executables():
    executables = set()
    for dir in os.environ.get("PATH", "").split(os.pathsep):
        try:
            for name in os.listdir(dir):
                full_path = os.path.join(dir, name)
                if os.path.isfile(full_path) and os.access(full_path, os.X_OK):
                    executables.add(name)
        except FileNotFoundError:
            continue
    return executables

last_completion_text = None
tab_count = 0

def auto_complete(text, state):
    global last_completion_text, tab_count
    matches = set(cmd for cmd in Builtins_Completions if cmd.startswith(text))
    matches.update(exe for exe in get_path_executables() if exe.startswith(text))
    matches = sorted(matches)

    if not matches:
        return None

    if len(matches) == 1:
        if state == 0:
            last_completion_text = None
            tab_count = 0
            return matches[0] + " "
        return None

    common_prefix = os.path.commonprefix(matches)
    if len(common_prefix) > len(text):
        if state == 0:
            last_completion_text = common_prefix
            tab_count = 0
            return common_prefix
        return None

    if text != last_completion_text:
        last_completion_text = text
        tab_count = 0

    if tab_count == 0:
        tab_count += 1
        sys.stdout.write("\x07")
        sys.stdout.flush()
        return None

    if tab_count == 1:
        print()
        print("  ".join(matches))
        sys.stdout.write(f"$ {text}")
        sys.stdout.flush()
        tab_count += 1
        return None

    return None

def run_builtin(cmd, args):
    if cmd == "echo":
        print(" ".join(args))

    elif cmd == "type":
        if not args:
            print("type: missing argument", file=sys.stderr)
        else:
            name = args[0]
            if name in Builtins:
                print(f"{name} is a shell builtin")
            elif path := shutil.which(name):
                print(f"{name} is {path}")
            else:
                print(f"{name}: not found")

    elif cmd == "pwd":
        print(os.getcwd())

    elif cmd == "cd":
        if not args:
            target = os.path.expanduser("~")
        else:
            target = os.path.expanduser(args[0])
        try:
            os.chdir(target)
        except FileNotFoundError:
            print(f"cd: {target}: No such file or directory", file=sys.stderr)
        except NotADirectoryError:
            print(f"cd: {target}: Not a directory", file=sys.stderr)

    elif cmd == "history":
        global history_written

        if args and args[0] == "-r":
            if len(args) < 2:
                print("history: missing filename", file=sys.stderr)
                return
            path = args[1]
            try:
                with open(path, "r") as f:
                    for line in f:
                        line = line.rstrip("\n")
                        if line.strip() == "":
                            continue
                        history.append(line)
                        if readline:
                            readline.add_history(line)
            except FileNotFoundError:
                print(f"history: {path}: No such file or directory", file=sys.stderr)
            return
        
        if args and args[0] == "-w":
            if len(args) < 2:
                print("history: missing filename", file=sys.stderr)
                return
            path = args[1]
            try:
                with open(path, "w") as f:
                    for entry in history:
                        f.write(entry + "\n")
                history_written = len(history)
            except OSError as e:
                print(f"history: {e}", file=sys.stderr)
            return

        if args and args[0] == "-a":
            if len(args) < 2:
                print("history: missing filename", file=sys.stderr)
                return
            path = args[1]
            try:
                with open(path, "a") as f:
                    for entry in history[history_written:]:
                        f.write(entry + "\n")
                history_written = len(history)
            except OSError as e:
                print(f"history: {e}", file=sys.stderr)
            return

        if args:
            try:
                n = int(args[0])
                start = max(len(history) - n, 0)
            except ValueError:
                return
        else:
            start = 0
        
        for i in range(start, len(history)):
            print(f"{i + 1:5d}  {history[i]}")

    elif cmd == "exit":
        histfile = os.environ.get("HISTFILE")
        if histfile:
            try:
                with open(histfile, "a") as f:
                    for entry in history[history_written:]:
                        f.write(entry + "\n")
            except OSError:
                pass
        sys.exit(0)

def run_pipeline(command):
    commands = [shlex.split(c.strip()) for c in command.split("|")]
    prev_read = None
    processes = []

    for i, parts in enumerate(commands):
        if not parts:
            return

        cmd = parts[0]
        args = parts[1:]

        read_fd = write_fd = None
        if i < len(commands) - 1:
            read_fd, write_fd = os.pipe()

        used_prev_read = False
        used_write_fd = False

        if cmd in Builtins:
            old_stdin = sys.stdin
            old_stdout = sys.stdout

            if prev_read is not None:
                sys.stdin = os.fdopen(prev_read)
                used_prev_read = True

            if write_fd is not None:
                sys.stdout = os.fdopen(write_fd, "w")
                used_write_fd = True

            run_builtin(cmd, args)

            if used_prev_read:
                sys.stdin.close()
            if used_write_fd:
                sys.stdout.close()

            sys.stdin = old_stdin
            sys.stdout = old_stdout

        else:
            proc = subprocess.Popen(
                [cmd, *args],
                stdin=prev_read,
                stdout=write_fd,
                stderr=sys.stderr
            )
            processes.append(proc)

        if prev_read is not None and not used_prev_read:
            os.close(prev_read)

        if write_fd is not None and not used_write_fd:
            os.close(write_fd)

        prev_read = read_fd

    if processes:
        processes[-1].wait()

def main():
    global history_written

    histfile = os.environ.get("HISTFILE")
    if histfile:
        try:
            with open(histfile, "r") as f:
                for line in f:
                    line = line.rstrip("\n")
                    if line.strip() == "":
                        continue
                    history.append(line)
                    if readline:
                        readline.add_history(line)
            history_written = len(history)
        except FileNotFoundError:
            pass

    if readline:
        readline.set_completer(auto_complete)
        readline.parse_and_bind("tab: complete")
        readline.set_auto_history(False)

    while True:
        stdout = sys.stdout
        stderr = sys.stderr

        try:
            command = input("$ ")
        except EOFError:
            break

        if command.strip():
            history.append(command)
            if readline:
                readline.add_history(command)

        if "|" in command:
            run_pipeline(command)
            continue

        try:
            parts = shlex.split(command)
        except ValueError as e:
            print(f"error: {e}", file=sys.stderr)
            continue

        if not parts:
            continue

        cmd = parts[0]
        raw_args = parts[1:]

        args = []
        i = 0
        while i < len(raw_args):
            tok = raw_args[i]

            if tok in (">", "1>"):
                if i + 1 >= len(raw_args):
                    print("syntax error: expected file after >", file=sys.stderr)
                    break
                stdout = open(raw_args[i + 1], "w")
                i += 2

            elif tok in (">>", "1>>"):
                if i + 1 >= len(raw_args):
                    print("syntax error: expected file after >>", file=sys.stderr)
                    break
                stdout = open(raw_args[i + 1], "a")
                i += 2

            elif tok == "2>":
                if i + 1 >= len(raw_args):
                    print("syntax error: expected file after 2>", file=sys.stderr)
                    break
                stderr = open(raw_args[i + 1], "w")
                i += 2

            elif tok == "2>>":
                if i + 1 >= len(raw_args):
                    print("syntax error: expected file after 2>>", file=sys.stderr)
                    break
                stderr = open(raw_args[i + 1], "a")
                i += 2

            else:
                args.append(tok)
                i += 1
        else:
            try:
                if cmd in Builtins:
                    old_stdout = sys.stdout
                    old_stderr = sys.stderr
                    sys.stdout = stdout
                    sys.stderr = stderr
                    run_builtin(cmd, args)
                    sys.stdout = old_stdout
                    sys.stderr = old_stderr
                else:
                    path = shutil.which(cmd)
                    if not path:
                        print(f"{cmd}: command not found", file=stderr)
                    else:
                        subprocess.run([cmd, *args], stdout=stdout, stderr=stderr)
            finally:
                if stdout is not sys.stdout:
                    stdout.close()
                if stderr is not sys.stderr:
                    stderr.close()

if __name__ == "__main__":
    main()
