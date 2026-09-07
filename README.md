# GenPipes Assistant

GenPipes Assistant is a terminal assistant for [GenPipes](https://genpipes.readthedocs.io/) on
Rorqual. You describe the analysis you want in plain English; it writes the GenPipes command, shows
you exactly what would be submitted, and waits for you to approve it. Afterwards it tracks the run —
what is queued, what failed, and why.

```
  ask ──▶ generate ──▶ GATE ──▶ submit ──▶ watch
                        ▲
                        you
```

**No job submission or interactive Slurm allocation reaches Slurm without your explicit
`/approve`.** That is enforced deterministically in the agent's graph, not by asking the model to be
careful.

It does not install or configure GenPipes. It uses the GenPipes environment you already have,
including your own allocation.

**GenPipes Assistant has been developed and validated on the Digital Research Alliance of Canada's
Rorqual cluster using GenPipes 6.1.1.** No other cluster, scheduler or GenPipes version has been
validated, and none is currently claimed as supported. If you run it elsewhere, you are the first
person to do so.

## Prerequisites

1. **A Rorqual account**, with an allocation (`RAP_ID`).
2. **GenPipes 6.1.1 already configured and working in your shell**, per the official GenPipes setup
   instructions: <https://genpipes.readthedocs.io/>.
3. **An API key** for a large-language-model provider. Anthropic (Claude) is the validated one.

You have what the assistant needs when both of these work in a fresh login shell on Rorqual:

```bash
module load mugqic/genpipes/6.1.1     # must succeed
echo "$RAP_ID"                        # must be non-empty
```

`RAP_ID` is your allocation. GenPipes puts `-A $RAP_ID` on every job, so without it Slurm rejects
the whole run — the assistant reads it from your environment and never invents one. Without it you
can still talk, build a run and take it to the gate; you just cannot submit.

## Install

```bash
git clone https://github.com/philobourque/genpipe-workflow-assistant ~/genpipe-workflow-assistant
```

That is the whole install. There is no `pip install` step, no virtual environment to create, and
nothing inside `start_agent.sh` to edit.

## Launch it from your project directory

```bash
cd /path/to/where/you/want/the/run
~/genpipe-workflow-assistant/start_agent.sh
```

**The directory you launch from is where the run is written.** GenPipes puts `job_output/`, the
generated `cmd.sh`, the job list and every pipeline output directory there, and it is where the
assistant looks for a run afterwards. The launcher never changes directory — it finds its own
checkout independently — so launch it by path from wherever the analysis belongs.

Do not launch it from inside the clone. A run started there writes pipeline output into the
repository. `/where` shows every path the current session is using.

## What happens on first launch

The launcher does the setup for you, in this order:

1. **Checks the environment** — that `module` exists, that `mugqic/genpipes/6.1.1` resolves, and
   that `sbatch`, `squeue` and `sacct` are on `PATH`. The first two stop with an explanation; the
   third only warns.
2. **Loads Python** and unsets the `PYTHONPATH` that a loaded `mugqic/genpipes` exports.
3. **Creates its own virtual environment** and installs `requirements.txt` into it. This takes a few
   minutes and happens once.
4. **Asks what to call you**, pre-filled with your username. One keystroke to accept.
5. **Asks for your API key** if none is configured, and saves it to a `.env` file inside the clone
   at mode `0600` — never in the directory you launched from. What you type is masked, and the key
   is checked against its provider immediately, so a typo is reported at the prompt that caused it.
6. **Checks `RAP_ID`** and says so on the opening screen if it is missing.

Every later launch takes a fast path and prints nothing, unless `requirements.txt` has changed since
the environment was built, in which case it reinstalls first.

`/key` replaces the key later without restarting; `/model` switches provider or model.

## Try it without a cluster

To exercise the whole interface with no cluster, no allocation, no API key and no cost:

```bash
~/genpipe-workflow-assistant/start_agent.sh --fake --fake-llm
```

This is the one form that runs off Rorqual. It announces itself in amber on every launch.

## Using it

Type what you want in plain English. You are asked to name the run first — the name is how you
approve it and how you check on it later.

```
 ──────────────────────────────────────────────────────────────
  ❯ run dnaseq germline_snv on my readset, all steps
 ──────────────────────────────────────────────────────────────
```

Anything starting with `/` is a command. Press `/` to browse them, `Tab` to complete, `↑`/`↓` to
pick. Any unambiguous abbreviation works, so `/appr` is `/approve`. **Ctrl+C stops the agent, not
the session** — it abandons the answer in flight and returns the prompt with the conversation
intact. `Ctrl+D` or `/exit` leaves.

| | |
|---|---|
| **talking** | `/new` start a fresh conversation · `/verbose` show or fold away what the agent is doing |
| **deciding** | `/approve <name>` let a held run through to Slurm · `/modify <name>` change it before it launches · `/relaunch <name>` prepare a retry from a diagnosis · `/fork <name>` build a second run from an existing one · `/reject <name>` abandon it |
| **watching** | `/list` runs awaiting approval and live ones · `/view <name>` the command a run is · `/check <name>\|all` its overall status · `/jobs <name> [failed]` every job · `/monitor <name> [seconds]` watch until it changes · `/history [name]` the archive |
| **fixing** | `/diagnose <name>` investigate a failure · `/hold <name> [release]` stop queued jobs being scheduled · `/cancel <name>` scancel the rest · `/scan [path]` find runs already on disk · `/track <name> <job_list>` adopt a run started outside the assistant · `/sort [show]` hide rows from `/list` |
| **setup** | `/where` · `/user [name]` · `/model [provider [model]]` · `/key` · `/redraw` after resizing the terminal · `/help` · `/exit` |

## The approval gate

The moment a proposal contains something that submits, the graph **pauses** and draws what is about
to run. Nothing has reached Slurm at that point.

```
approve           /approve chipseq-0728
                  submits to Slurm — cannot be undone
modify            /modify chipseq-0728 <what to change>
                  rewrites the command, asks you again
reject            /reject chipseq-0728 [why]
                  abandons this run; nothing is submitted
```

**Approval is typed, never inferred.** Prose typed at the gate is routed to `/modify` — and a line
that means "yes" is refused, with the `/approve` command that would work printed underneath. No
sentence you type can cause a submission. A run is recorded as held before anything is submitted, so
a proposal parked at the gate can be approved from a later session.

The gate protects the scheduler, not the filesystem. Read
[docs/safety.md](docs/safety.md) before pointing the assistant at a directory containing real data.

## Documentation

| | |
|---|---|
| [docs/safety.md](docs/safety.md) | what the assistant can and cannot touch, and what leaves the cluster |
| [docs/runs-and-jobs.md](docs/runs-and-jobs.md) | what a run is, what a job is, and the states a run moves through |
| [docs/configuration.md](docs/configuration.md) | the four locations, every environment variable, and `.env` |
| [docs/troubleshooting.md](docs/troubleshooting.md) | error messages, what they mean, and known limitations |
| [docs/architecture.md](docs/architecture.md) | how the code is laid out and why |
| [docs/development.md](docs/development.md) | dev mode, the test suites, and CI |
| [docs/known-issues.md](docs/known-issues.md) | what is open, as of this writing |
