# Development

## Dev mode

```bash
~/genpipe-workflow-assistant/start_agent.sh --fake            # stubbed GenPipes and Slurm, real model
~/genpipe-workflow-assistant/start_agent.sh --fake --fake-llm # nothing real at all
```

`genpipe/dev/fakecluster.py` puts small stubs for `module`, `genpipes`, `sbatch`, `sacct`, `scancel`
and `squeue` at the front of `PATH`. Everything downstream runs unmodified: a `cmd.sh` is
"generated", running it writes a `job_output/` tree with per-job logs and a job list, and `sacct`
answers about those job ids.

The stubs validate their input, so `--fake` with a real model tests whether the model writes correct
GenPipes commands. `--fake-llm` adds a scripted stand-in for the model.

Either flag makes the launcher skip the cluster checks, since dev mode replaces the very commands
they look for — so this is the one form that runs off Rorqual. Dev mode announces itself in amber on
every launch.

`GENPIPE_FAKE_STATE` picks what the stubbed cluster presents: `happy`, `running`, `failed-oom`
(default), `failed-missing-input`, or `dying`.

## Running the suites

The suites are deliberately **not pytest**. Each file is a standalone script that prints every check
it makes and exits 0 or 1:

```bash
python3 tests/test_gate.py
```

Most need nothing but the standard library. Ten of them need the pinned agent stack, and run from
the virtual environment the launcher built:

```bash
unset PYTHONPATH                     # see below
~/scratch/biomni-venv/bin/python tests/test_capability.py
```

`unset PYTHONPATH` matters: a loaded `mugqic/genpipes` module points `PYTHONPATH` at GenPipes' own
3.13 standard library, and a 3.12 virtual environment reading it fails with `SRE module mismatch`.
That is environmental, not a regression in this code.

## CI

`.github/workflows/tests.yml` runs two jobs in parallel on every push. Both must pass; the split is
about install cost, not about one mattering less than the other.

- **offline** — no dependencies beyond the standard library, no API key, no cluster, answers in
  seconds: the gate's invariants, the run registry and job parsing, the environment preflight, the
  settings file, the launch contract, and every renderer. It ends with a step that asserts
  `import genpipe` leaves biomni out of `sys.modules`.
- **agent** — installs `requirements.txt` exactly (`agent/graph.py` reaches into LangGraph's
  snapshot and interrupt internals, which are not a stable API across versions) and drives the real
  gated graph: the capability boundary, the full command surface, and the hold → approve → submit
  lifecycle. No API key; every provider call is a stub.

`tests/test_gate.py` is the one that must never fail: two lists, of code that must be gated and code
that must not, drawing one boundary.

Not in CI: `tests/test_app.py`, which drives a real pty through `pyte`, and everything in
`testcases/`. Both run on the cluster before a release.

## Manual test cases

`testcases/` holds walkthroughs of the whole product on Rorqual, including runs against real Slurm
with GenPipes' own CIT (chr19) data. See [`testcases/README.md`](../testcases/README.md) — **the
cluster cases spend real allocation.**

## Tools

`tools/` are dev-only scripts, imported by nothing:

| | |
|---|---|
| `genpipes_facts.py` | run on a machine with a real GenPipes install; introspects its argparse parsers and writes `genpipe/pipelines/genpipes_facts.json` |
| `capture_welcome.py` | prints the welcome screen's exact bytes |
| `ansishot.py` | renders captured ANSI output to PNG/GIF, for screenshots |
