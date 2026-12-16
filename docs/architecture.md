# Architecture

The terminal interface is the only interface. There is no alternative front end, and one is not
planned: an interface that reached the scheduler without passing the gate would be a second door
into the one thing this product exists to prevent.

## Layout

```
genpipe/
  __init__.py            the map, and the boundary rule
  __main__.py            python -m genpipe -- the entry point
  cli.py                 the command loop, the command table, startup

  environment/           the machine this runs on
    settings.py            reads back the .env the app itself writes; owns ROOT
    preflight.py           RAP_ID blocks a submission, JOB_MAIL only warns

  pipelines/             what GenPipes is, and reading a request against it
    slots.py               what each pipeline and protocol requires; the ini table
    usage.py               parses `genpipes <pipeline> --help`
    readset.py             a readset file, built from filenames and never from data
    intake.py              reads a request against slots, and finds what is missing
    genpipes.md            the grammar document handed to the model
    genpipes_facts.json    generated from a real install by tools/genpipes_facts.py

  runs/                  what a run is, and what happened to it
    registry.py            the run record, the job list, Slurm state, triage, scan
    prep.py                preparation carried across turns
    provenance.py          where a run's config values came from

  gate/                  what may be submitted, and how a proposal changes first
    rules.py               the gate, as pure functions over command text
    wander.py              refuses searches outside the working folder
    modify.py              legal rows, the three validation tiers, panel entries
    mirror.py              the generated command, rendered back as flag-shaped rows
    override.py            the one ini this tool writes
    diagnosis.py           the /diagnose answer contract: SHAPE and parse()
    relaunch.py            a diagnosis becomes a prepared retry, with no model call

  terminal/              everything printed, and everything read
    display.py             output; parse() is UI-agnostic on purpose
    ui.py                  input: prompt box, completion, spinner, paste
    theme.py               the palette

  agent/                 the gated graph and the model
    capabilities.py        the closed table of actions the model may call
    interrupt.py           Ctrl-C, against biomni's worker thread
    telemetry.py           optional in-process counters
    metering.py            prompt caching and usage accounting
    graph.py               GenpipeA1: A1's graph with the gate spliced into it

  dev/
    fakecluster.py         stand-ins for GenPipes, Slurm and the model
```

Each folder depends only on the ones above it. The import graph is a strict DAG — there are no
cycles, and two places keep it that way on purpose: `usage.py` refuses to hold a "row" concept
because `modify` imports `gate` and a row table there would close the circle, and `intake.py` defers
its `gate` and `runs` imports to call time.

## The boundary that matters

**Only `agent/graph.py` and `cli.py` import biomni, langgraph or langchain.** Everything else is
standard library and nothing else.

That is what lets the safety-critical question — does this code submit to a scheduler? — be answered
in seconds on every push, with no agent stack, no API key and no cluster. CI asserts that
`import genpipe` pulls in no heavy dependency, and every subpackage `__init__.py` is a docstring
with no imports so that importing one folder never drags in another.

Adding a heavy import to a module in the first group is not a detail — it takes CI with it.

## The grammar document

`genpipe/pipelines/genpipes.md` is what the model is given as "software": the environment contract,
the `-c` config-layering rule, the protocol-to-feature-ini mapping, and how to read a failure. It
lives beside the code that reads it rather than at the repo root, so `cli.GRAMMAR_PATH` resolves
wherever the package is installed from.

It records nothing that `genpipes <pipeline> --help` can answer — step lists especially — because
that is version-exact and a copy here would go stale silently. It is pinned to GenPipes 6.1.1.

`genpipes_facts.json` beside it is generated from a real GenPipes install by
`tools/genpipes_facts.py`. `slots.py` is still what the product reads at runtime — it has to work on
a machine with no GenPipes — but CI compares the two, so the table can no longer drift from the
software silently.

## Known structural debt

Two things are deliberately left for a later pass:

- **Five modules are very large**: `terminal/display.py` (~5500 lines), `agent/graph.py` (~4500),
  `cli.py` (~3700), `runs/registry.py` (~3500) and `gate/modify.py` (~2200). Each already carries
  section banners that map onto submodules, and `runs/registry.py` in particular is chaptered almost
  1:1. The reason they were not split alongside the move into folders: the suites monkeypatch module
  globals (`display.VERBOSE`, `display._tty`, `cli.ENV_PATH`, `runs.query_states`) and reach into
  private names in about 150 places. A global set on a package `__init__` is not the global a
  submodule reads, so splitting a module into a package is where those stop working — it needs to be
  its own change, with its own review.

- **The proposal is an untyped dict.** `gate.rules.build_proposal()` returns a dict that flows
  through `agent/graph.py`, `terminal/display.py`, `gate/modify.py`, `gate/mirror.py`,
  `gate/override.py` and `gate/relaunch.py`, all of which read and write its keys by convention.
  It is the seam between the folders above, and the natural next thing to give a schema.
