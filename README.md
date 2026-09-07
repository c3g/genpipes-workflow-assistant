# GenPipes Assistant

A terminal assistant for [GenPipes](https://genpipes.readthedocs.io/) on Rorqual. You describe the
analysis you want in plain English; it writes the GenPipes command, shows you exactly what would be
submitted, and waits for you to approve it. Afterwards it tracks the run — what is queued, what
failed, and why.

![The assistant at its prompt](docs/images/welcome.png)

**Nothing reaches Slurm without your explicit `/approve`.** No job submission, no interactive
allocation. That is enforced deterministically in the agent's graph, not by asking the model to be
careful.

It does not install or configure GenPipes. It uses the GenPipes environment you already have,
including your own allocation.

**GenPipes Assistant has been developed and validated on the Digital Research Alliance of Canada's
Rorqual cluster using GenPipes 6.1.1.** No other cluster, scheduler or GenPipes version has been
validated, and none is currently claimed as supported. If you run it elsewhere, you are the first
person to do so.

## Install

```bash
git clone https://github.com/philobourque/genpipe-workflow-assistant ~/genpipe-workflow-assistant
```

That is the whole install. There is no `pip install` step, no virtual environment to create, and
nothing inside `start_agent.sh` to edit.

## Try it first, with nothing real

Before you need a cluster, an allocation or an API key, you can drive the entire interface — the
conversation, the gate, `/approve`, a failing run and `/diagnose` — against a stubbed GenPipes and a
stubbed Slurm, at no cost:

```bash
~/genpipe-workflow-assistant/start_agent.sh --fake --fake-llm
```

This is the one form that runs off Rorqual. It announces itself in amber on every launch, so you can
never mistake it for the real thing. The first launch spends a few minutes building its virtual
environment; after that it starts immediately.

## What you need for real runs

1. **A Rorqual account**, with an allocation (`RAP_ID`).
2. **GenPipes 6.1.1 already configured and working in your shell**, per the official GenPipes setup
   instructions: <https://genpipes.readthedocs.io/>.
3. **An API key** for a model provider. Anthropic (Claude) is the validated one.

You have what the assistant needs when both of these work in a fresh login shell:

```bash
module load mugqic/genpipes/6.1.1     # must succeed
echo "$RAP_ID"                        # must be non-empty
```

`RAP_ID` is your allocation. GenPipes puts `-A $RAP_ID` on every job, so without it Slurm rejects the
whole run — the assistant reads it from your environment and never invents one. Without it you can
still talk, build a run and take it all the way to the gate; you just cannot submit.

## Launch it on your data

```bash
cd /path/to/where/you/want/the/run
~/genpipe-workflow-assistant/start_agent.sh
```

**The directory you launch from is where the run is written.** GenPipes puts `job_output/`, the
generated `cmd.sh`, the job list and every pipeline output directory there, and it is where the
assistant looks for a run afterwards. The launcher never changes directory — it finds its own
checkout independently — so launch it by path from wherever the analysis belongs.

Do not launch it from inside the clone: a run started there writes pipeline output into the
repository. `/where` shows every path the current session is using.

On first launch it checks your environment, builds its virtual environment, asks what to call you,
and asks for an API key if none is set. The key is written to a `.env` file **inside the clone** at
mode `0600` — never into the directory you launched from. `/key` replaces it later; `/model`
switches provider or model.

## Your first run

Type what you want. You do not need to know GenPipes' flag names.

```
❯ run rnaseq stringtie steps 1-5, everything is in ~/projects/mouse-rnaseq
```

If something is genuinely ambiguous — two files could be the readset, say — it asks, and you pick
from a list. Then it stops and shows you this:

![The approval gate](docs/images/gate.png)

That box is the whole point of the tool. The run has been given a name (`rnaseq-stringtie-0907`
here, derived from the command rather than invented before anyone saw it), the command is laid out
flag by flag, and **nothing has been submitted.** From here:

```
/approve rnaseq-stringtie-0907     submits to Slurm — cannot be undone
/modify  rnaseq-stringtie-0907     change something, then ask again
/reject  rnaseq-stringtie-0907     abandon it; nothing is submitted
```

**Approval is typed, never inferred.** Prose typed at the gate is routed to `/modify`, and a line
that means "yes" is refused with the `/approve` command that would work printed underneath. No
sentence you type can cause a submission.

A run is recorded as held *before* anything is submitted, so a proposal parked at the gate survives
closing the terminal and can be approved in a later session.

Once it is running:

```
❯ /check rnaseq-stringtie-0907      did it work?
❯ /jobs rnaseq-stringtie-0907       what each of the 15 jobs is doing
❯ /diagnose rnaseq-stringtie-0907   if something broke, why
```

## Commands

Anything starting with `/` is a command. Press `/` to browse them, `Tab` to complete, `↑`/`↓` to
pick. Any unambiguous abbreviation works, so `/appr` is `/approve`.

These are the ones you need on day one:

| | |
|---|---|
| `/list` | runs awaiting approval, and live ones |
| `/check <name>\|all` | did it work? |
| `/approve <name>` · `/modify <name>` · `/reject <name>` | the three things you can do at the gate |
| `/diagnose <name>` | investigate a failure |
| `/where` | every path this session is using |
| `/help` | everything else |

There are about twenty more — forking a run, adopting one started outside the assistant, building a
readset file from FASTQ filenames, holding queued jobs. See
[docs/commands.md](docs/commands.md) for the full list.

**Ctrl+C stops the agent, not the session.** It abandons the answer in flight and returns the prompt
with the conversation intact. `Ctrl+D` or `/exit` leaves.

## What it costs

You bring your own API key, so model usage is billed to you. In practice that stays small, because
the assistant is deliberately not chatty with the model:

- **`/diagnose` is the only command that spends a model call.** Every other command — `/list`,
  `/check`, `/jobs`, `/history`, `/where` — is answered from Slurm and from the run registry, with
  no model involved.
- Building a run costs the conversation you have while building it, and nothing more.
- `/diagnose` reads the failed jobs' logs and sends them, so it is the one command whose cost
  depends on how much your pipeline wrote before it broke.

Cluster time is your own allocation, spent only after you type `/approve`.

## Getting help

`/help` inside the app lists every command. `/where` answers "where did that go?".
[docs/troubleshooting.md](docs/troubleshooting.md) has every error message the launcher and the app
can print, and what to do about each.

If something is wrong, please open an issue on the repository — and say which cluster you were on
and what `/where` reported, since almost every environment problem shows up there first.

## Documentation

| | |
|---|---|
| [docs/commands.md](docs/commands.md) | every command, grouped by what you are doing |
| [docs/safety.md](docs/safety.md) | what the assistant can and cannot touch, and what leaves the cluster |
| [docs/runs-and-jobs.md](docs/runs-and-jobs.md) | what a run is, what a job is, and the states a run moves through |
| [docs/configuration.md](docs/configuration.md) | the four locations, every environment variable, and `.env` |
| [docs/troubleshooting.md](docs/troubleshooting.md) | error messages, what they mean, and known limitations |
| [docs/architecture.md](docs/architecture.md) | how the code is laid out and why |
| [docs/development.md](docs/development.md) | dev mode, the test suites, and CI |
| [docs/known-issues.md](docs/known-issues.md) | what is open, as of this writing |
