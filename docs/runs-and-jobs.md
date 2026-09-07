# Runs and jobs

A **run** is one GenPipes invocation: the thing you named, the command you approved. A **job** is one
Slurm job inside it, and GenPipes turns a single run into dozens or hundreds.

So `/check` answers "did it work?" about the run, and `/jobs` answers "what broke?" about each job,
grouped by step. Both read `sacct` rather than inferring state from files on disk, because a job that
never started and a job that was killed leave no artifacts to read. Reading the filesystem is what
made a run that died at 10:12 report as healthy and in progress.

## The states a run moves through

A run's life is `held → submitted → gone`, with `abandoned` as the branch off `held`:

| | |
|---|---|
| **held** | Stopped at the gate, nothing submitted. Recorded before anything reaches Slurm, so a decision you leave behind survives closing the terminal. |
| **submitted** | On the scheduler. |
| **gone** | The job list is no longer on disk — a scratch purge, say. It leaves `/list`; `/history` still has it. |
| **abandoned** | You rejected it. Terminal: nothing is submitted or regenerated. |

Submission evidence beats everything else. If jobs were really submitted, the run says so, even if a
checkpoint elsewhere still thinks it is waiting for approval.

## Finding a run again

`/check` looks for a run in the directory the session is using. If you launched the assistant
somewhere else than the run, it will not find it:

- `/track <name> <job_list_path>` adopts a run started outside the assistant.
- `/scan [path]` discovers runs already on disk, from job-list filenames and directory structure
  alone — it opens no data file.
- `/where` shows every path the current session is using.

## `/diagnose`

`/diagnose <name>` is the only command that costs a model call. It first asks Slurm which jobs
failed and reads those specific logs off disk, shows you that as evidence, and only then asks the
model to explain the cause and propose a fix.

Which logs belong to the run being diagnosed is decided deterministically. A working directory
accumulates runs, and the same step re-run a week later writes the same job name into the same
folder — diagnosing a July failure from August's logs is a defect the evidence layer exists to
prevent.

`/relaunch <name>` turns that diagnosis into a prepared retry: it writes the proposed override,
takes the step range from the generated facts rather than from the model, records the lineage, and
stops at the gate. It never submits, and it never writes to the original run.
