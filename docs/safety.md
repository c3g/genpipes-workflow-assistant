# What it can and cannot touch

Read this before pointing the assistant at a directory containing real data.

## The gate protects the scheduler, not the filesystem

It holds anything that would submit a job or take an allocation, whether it comes through GenPipes
or goes to Slurm directly:

| Held for `/approve` | Runs freely |
|---|---|
| `bash <script>.sh`, `submit_genpipes`, `chunk_genpipes.sh` | `squeue`, `sacct`, `sinfo`, `scontrol show` |
| `sbatch`, `srun`, `salloc` | `scancel`, `scontrol hold`/`release` |

Reading a script that *contains* those words is not submitting one, so `grep sbatch cmd.sh` and the
rest of the agent's ordinary inspection stay free.

Everything else the agent decides to do — reading files, listing directories, running GenPipes'
generation step, writing config files — runs without asking you. It has whatever access your account
has. **Treat it as a capable colleague at your own shell prompt, not as a sandbox.**

One exception: recursive searches (`find`, `du`, `tree`, `ls -R`, `grep -r`, Python's `os.walk` and
the like) are refused outside the working folder, unless you named the path, or it is
`$GENPIPES_INIS` or a pipeline's public test data. So is reading `~/.bashrc`, `~/.bash_profile`,
`~/.profile` and `~/.ssh`. This is a check on command text that stops a model wandering, not a
security boundary. `tests/test_wander.py` holds the two lists.

`tests/test_gate.py` is the suite that must never fail: two lists, of code that must be gated and
code that must not, drawing one boundary — scheduler submission and allocation are gated, scheduler
observation and inspection are not.

## Approval is typed, never inferred

`/approve` is the only command that releases a held run to the scheduler. Prose typed at the gate is
routed to `/modify`, and a line that means "yes" is refused with the `/approve` command that would
work printed underneath. No sentence you type can cause a submission.

`RAP_ID` is re-checked at the gate. Without one, the gate reports `cannot submit` and withholds
approval rather than spending it on jobs Slurm would reject.

The run is recorded as held *before* anything is submitted, so a proposal parked at the gate can be
approved from a later session, and a decision you leave behind survives closing the terminal.

## What leaves the cluster

The assistant sends to your chosen model provider:

- the GenPipes grammar document (`genpipe/pipelines/genpipes.md`),
- your side of the conversation,
- the commands the agent runs and their output,
- and, when you run `/diagnose`, the text of the failed jobs' log files.

Sample names, file paths and readset contents appear in generated commands and therefore go too.
Nothing else is transmitted anywhere.

## What it deliberately does not read

`/readset` pairs `_R1`/`_R2` by **filename** and never opens a FASTQ. `/scan` recognises runs from
job-list filenames, generated command names and directory structure, and opens no data file. Neither
reads a BAM, a VCF or a result table.

## No usage data is collected

There is no analytics or reporting call anywhere in the code. `/telemetry` and `GENPIPE_TELEMETRY`
refer to in-process timings printed on your own terminal.

Nothing is downloaded in the background either — the underlying agent framework's data lake is
explicitly disabled.
