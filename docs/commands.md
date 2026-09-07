# Commands

Anything starting with `/` is a command. Press `/` to browse them, `Tab` to complete, `↑`/`↓` to
pick. Any unambiguous abbreviation works, so `/appr` is `/approve`. `↑` at an empty prompt walks back
through the session's history.

`/help` inside the app prints this list, with two exceptions noted below.

## Talking

| | |
|---|---|
| `/new` | start a fresh conversation |
| `/verbose [off]` | show or fold away what the agent is doing — the commands it runs and their output, including what has already scrolled past |

## Deciding — the gate

Only `/approve` releases a run to the scheduler, and it must be typed. See [safety.md](safety.md).

| | |
|---|---|
| `/approve <name>` | let a held submission through to Slurm. **Cannot be undone** |
| `/modify <name> [what to change]` | change a run before it is launched; omit the change to pick from what's there |
| `/reject <name> [why]` | abandon a held run; nothing is submitted |
| `/relaunch <name>` | prepare a retry from a diagnosed fix — deterministic, and it stops at the gate like anything else |
| `/fork <name>` | build a second run from an existing one, as its own run with its own name |

## Watching

None of these cost a model call.

| | |
|---|---|
| `/list` | runs awaiting approval, and live ones |
| `/check <name>\|all` | the run's overall status |
| `/jobs <name> [failed]` | every job and its state, grouped by step |
| `/monitor <name> [seconds]` | watch a run until its state changes |
| `/view <name>` | the command a run is, and what it takes |
| `/history [name]` | the archive of every run recorded |

## Fixing

| | |
|---|---|
| `/diagnose <name>` | investigate why a run failed. **The only command that spends a model call** |
| `/hold <name> [release]` | stop a run's queued jobs being scheduled, or release them |
| `/cancel <name>` | `scancel` a run's remaining jobs |
| `/scan [path]` | find GenPipes runs already on disk, from filenames and structure alone |
| `/track <name> <job_list>` | adopt a run launched outside the assistant |
| `/sort [show]` | tick rows to hide from `/list`; `show` undoes it |

## Setup

| | |
|---|---|
| `/where` | the cluster, and every path this session reads or writes |
| `/user [name]` | show or change what it calls you |
| `/model [provider [model]]` | show or switch the model behind this |
| `/key` | add or rotate an API key |
| `/readset [dir\|schema]` | build a readset file from the FASTQ filenames in a directory, or print the format. **Not listed in `/help`** |
| `/redraw` | draw the last panel again at the current width, after resizing the terminal |
| `/telemetry` | generate/execute/checkpoint timings. **Not listed in `/help`**; off unless `GENPIPE_TELEMETRY=1` |
| `/help` | this list |
| `/exit` | leave (`Ctrl+D` also works) |

## Not a command

**Ctrl+C stops the agent, not the session.** It abandons the answer in flight and returns the prompt
with the conversation intact. At an idle prompt it clears the line. It never exits.

Multi-line pastes are folded onto the input line rather than the first newline submitting a
half-written command.
