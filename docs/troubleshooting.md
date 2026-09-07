# Troubleshooting

| What you see | What it means | What to do |
|---|---|---|
| `No 'module' command here` | not on Rorqual, or not on a login node | log in to Rorqual. To try the interface anywhere, add `--fake --fake-llm` |
| `GenPipes 6.1.1 is not visible to 'module' here` | GenPipes is not configured in your shell | follow the official GenPipes setup, then confirm with `module load mugqic/genpipes/6.1.1` |
| `Could not load python/3.12.4` | the Python module is unavailable | on Rorqual it should be there; check with `module spider python` |
| `Slurm command(s) not on PATH` | `sbatch`/`squeue`/`sacct` missing | a warning only. Generation and the gate still work; submission and monitoring do not |
| `Could not create a virtual environment at …` | `~/scratch` is unwritable or full | set `GENPIPE_VENV` to somewhere writable |
| `RAP_ID BLOCKS SUBMISSION` at startup, or `cannot submit` at the gate | no allocation in your environment | export `RAP_ID` in your shell profile and start a new session. Find yours in [CCDB](https://ccdb.alliancecan.ca/) or with `sacctmgr show associations user=$USER` |
| The key prompt appears every launch | `.env` could not be saved | usually a full home quota; the message says which error |
| `/check` cannot find a run you submitted | it was launched from a different directory | `/track <name> <job_list_path>`, or `/scan <path>`. `/where` shows the current directory |
| `SRE module mismatch` running Python by hand | a loaded `mugqic/genpipes` set `PYTHONPATH` to GenPipes' 3.13 library | `unset PYTHONPATH`. The launcher already does this |

## Known limitations

- **Validated on Rorqual with GenPipes 6.1.1 only.** Other clusters and other GenPipes versions are
  untested. The GenPipes version is written into the grammar the model is given. The code contains
  cluster-configuration mappings for several other Alliance systems, and the Python module name can
  be overridden; neither is a statement that the assistant works there.
- **The gate covers scheduler submission and allocation, not the filesystem.** The agent can read
  and write files in your account without asking. See [safety.md](safety.md).
- **Anthropic is the validated provider.** OpenAI, Gemini and Groq are selectable but unvalidated.
- **`/diagnose` costs a model call**; no other command does.
- **The model can be wrong.** The gate exists so that being wrong is visible and cheap — read the
  proposal before approving it.
