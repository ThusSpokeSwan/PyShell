# Mini Shell in Python

A minimal Unix-like shell implemented in Python.  
This project explores how shells parse commands, execute programs, manage pipelines, handle I/O redirection, and maintain command history.

## Features

### Built-in Commands
- echo
- type
- pwd
- cd
- history
  - history
  - history n
  - history -r <file>
  - history -w <file>
  - history -a <file>
- exit

### External Commands
- Executes binaries found in $PATH
- Uses Python’s subprocess module for process execution

### Pipelines
Supports piping commands using `|`:

    ls | grep py | wc -l
    
(Example shown for Unix-like systems; Windows equivalent commands also work.)

### Input / Output Redirection
- Standard output:
  - `>` / `1>`
  - `>>` / `1>>`
- Standard error:
  - `2>`
  - `2>>`

Examples:

    ls > out.txt
    ls invalid_file 2> error.txt

### Command History
- Tracks command history in memory
- Optional persistence via $HISTFILE
- Histroy navigation (↑ / ↓) when `readline` is available

### Tab Completion
- Autocompletes built-in commands
- Autocompletes executables available in $PATH
- Displays suggestions on repeated TAB when supported by the terminal

## Project Structure

    .
    ├── app/
    │   └── main.py
    ├── pyproject.toml
    ├── README.md
    └── .gitignore

## How to Run

Run directly:

    python app/main.py

Note: Some command behavior (such as tab completion) may vary depending on the operating system and terminal emulator.


## Implementation Notes

- Command parsing is handled using shlex
- Redirection operators are parsed manually
- Pipelines are implemented using os.pipe() and file descriptors
- Built-in commands fully support piping and redirection
- History and autocompletion use `readline` when available

## Limitations

- No job control (fg, bg)
- No signal handling (Ctrl+C, Ctrl+Z)
- No glob expansion (*, ?)
- No environment variable expansion ($VAR)

## Motivation

This project was built to gain hands-on experience with Unix internals, process management, and shell behavior beyond high-level scripting.

## Acknowledgements

This project was originally inspired by the **Codecrafters – Build Your Own Shell** challenge.

## License

MIT
