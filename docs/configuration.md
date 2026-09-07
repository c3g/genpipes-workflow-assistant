# Configuration

Everything here has a working default. `/where` shows what the current session resolved.

## The four locations

| | What is there | Default |
|---|---|---|
| **Your analysis directory** | GenPipes output: `job_output/`, the generated `cmd.sh`, the job list, pipeline results | the directory you launched from — there is no variable, deliberately |
| **The clone** | The source, and `.env` with your API key, provider, model and name | wherever you cloned it |
| **Assistant state** | The checkpoint database (which is what lets a held run be approved in a later session) and the run registry | `~/scratch/biomni_data` |
| **Virtual environment** | `requirements.txt`, installed | `~/scratch/biomni-venv` |

Your data and the clone stay separate: pipeline output never lands in the repository, and your API
key never lands in your project directory.

## Environment variables

### Read by `start_agent.sh`

Set these in your shell, not in `.env` — the launcher reads them before the app exists.

| | |
|---|---|
| `GENPIPE_VENV` | where the virtual environment is built. Default `~/scratch/biomni-venv` |
| `GENPIPE_PYTHON_MODULE` | which Python module to load. Default `python/3.12.4`. Python 3.12 is the only version this is tested on |
| `GENPIPE_SKIP_GENPIPES_CHECK` | launch even though `mugqic/genpipes/6.1.1` does not resolve |

### Read by the assistant

Settable in `.env` — see [`.env.example`](../.env.example).

| | |
|---|---|
| `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`, `GROQ_API_KEY` | written by the first-launch prompt and by `/key` |
| `GENPIPE_LLM_SOURCE`, `GENPIPE_LLM_MODEL` | which provider and model; `/model` writes these. Defaults to Anthropic `claude-sonnet-5` |
| `GENPIPE_AGENT_WORKDIR` | the parent of the assistant's state directory. Default `~/scratch` |
| `GENPIPE_ENV_FILE` | where the settings file lives |
| `GENPIPE_THEME` | `light` or `dark`. `NO_COLOR=1` disables colour entirely |

### Dev mode

| | |
|---|---|
| `GENPIPE_FAKE`, `GENPIPE_FAKE_LLM` | the same as the `--fake` / `--fake-llm` flags |
| `GENPIPE_FAKE_STATE` | what the stubbed cluster presents: `happy`, `running`, `failed-oom` (default), `failed-missing-input`, `dying` |
| `GENPIPE_TELEMETRY` | in-process timings and node call counts, printed on your own terminal |

## How `.env` is read

Anything already exported in your shell wins over what `.env` says. Paths in `.env` must be
absolute: the assistant parses that file itself and expands nothing, so a `~` stays a literal
character.

The file is read through an allow-list rather than "whatever is in there". It is a plain text file
loaded at startup with no supervision, so a stray `PATH=` or `PYTHONPATH=` line in it must not be
able to reconfigure the interpreter reading it.

`RAP_ID` and `JOB_MAIL` are deliberately absent from every list above. They belong to GenPipes and
come from your shell. `RAP_ID` blocks a submission when missing; `JOB_MAIL` addresses job
notification mail and nothing else, so a missing or misspelled one never blocks anything.
