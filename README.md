# WinCliAgent

A LangGraph agent that takes a natural-language prompt, converts it into a
**Windows CLI command** using the OpenAI API, executes it, and shows the output.

## How it works

```
prompt --> [generate] --> [safety] --> (execute | blocked) --> output
             (GPT)         (screen)      (PowerShell)
```

- **generate** — GPT translates your request into a single Windows command
  (`dir`, `type`, `ipconfig`, `Get-ChildItem`, ...). The system prompt forbids
  Unix-only commands.
- **safety** — a screen blocks obviously destructive commands (`format`,
  `shutdown`, recursive deletes, `diskpart`, ...).
- **execute** — the command runs and its stdout/stderr/exit code are captured.

### A note on running "Windows" commands off Windows

Real Windows commands need a Windows shell. To make this testable on macOS and
inside a Linux Docker container, the executor runs commands through
**PowerShell Core (`pwsh`)**, which is cross-platform and understands Windows
command aliases (`dir`, `type`, `copy`, `del`, `echo`) and cmdlets. On an actual
Windows host the same code uses the native `pwsh`/`powershell`/`cmd`.

## Project layout

```
WinCliAgent/
  agent/
    state.py      # shared graph state
    llm.py        # OpenAI prompt -> command
    safety.py     # destructive-command screen
    executor.py   # runs commands via pwsh
    nodes.py      # LangGraph nodes
    graph.py      # graph definition (pauses before execute)
  main.py         # CLI entry point
  tests/test_agent.py
  Dockerfile
  docker-compose.yml
  requirements.txt
  .env            # your OPENAI_API_KEY (gitignored)
```

## Configuration

The key lives in `.env` (already created, and gitignored):

```
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
```

## Run on the Mac (no command execution)

`pwsh` is not installed on the Mac, so locally you can only generate commands.
Full execution happens in Docker.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py "show my ip configuration"   # generates the command
```

## Run + test in Docker (full execution)

This is the recommended way to test, since the container has PowerShell.

### 1. Build and start the container

```bash
docker compose build      # first build downloads PowerShell (~65MB), can take a few minutes
docker compose up -d
```

### 2. Log into the container

```bash
docker compose exec wincliagent bash
```

You're now inside the container at `/app` (your project is mounted live).

### 3. Run the agent inside the container

```bash
# one-shot, with a confirmation prompt:
python main.py "list all files in the current directory"

# one-shot, auto-execute (no confirmation):
python main.py --auto "show the contents of requirements.txt"

# interactive REPL:
python main.py
> show running processes
> exit
```

### 4. Run the tests

```bash
python tests/test_agent.py
```

### One-liners (without logging in)

```bash
docker compose exec -T wincliagent python main.py --auto "list files"
docker compose exec -T wincliagent python tests/test_agent.py
```

### Stop the container

```bash
docker compose down
```

## Usage summary

| Command | Behavior |
|---|---|
| `python main.py "<request>"` | Generate, ask to confirm, then run |
| `python main.py --auto "<request>"` | Generate and run without confirming |
| `python main.py` | Interactive REPL |
