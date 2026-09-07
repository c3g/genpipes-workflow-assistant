"""A GenPipes assistant: talk to it in English, and nothing reaches Slurm
without your approval.

Import nothing here. `import genpipe` must stay free of biomni, langgraph and
langchain, because CI imports this package with none of them installed -- see
the boundary below. The same rule holds for every subpackage's __init__.

THE LAYOUT. Each folder depends only on the ones above it:

    environment/  the machine this runs on
        settings      reads back the .env the app itself writes; owns ROOT
        preflight     RAP_ID blocks a submission, JOB_MAIL only warns

    pipelines/    what GenPipes is, and reading a request against it
        slots         what each pipeline and protocol requires; the ini table
        usage         parses `genpipes <pipeline> --help`
        readset       a readset file, built from filenames and never from data
        intake        reads a request against slots, and finds what is missing
        genpipes.md            the grammar handed to the model
        genpipes_facts.json    generated from a real install

    runs/         what a run is, and what happened to it
        registry      the run record, the job list, Slurm state, triage, scan
        prep          preparation carried across turns
        provenance    where a run's config values came from

    gate/         what may be submitted, and how a proposal changes first
        rules         the gate, as pure functions over command text
        modify        legal rows, the three validation tiers, panel entries
        mirror        the generated command, rendered back as flag-shaped rows
        override      the one ini this tool writes
        diagnosis     the /diagnose answer contract: SHAPE and parse()
        relaunch      a diagnosis becomes a prepared retry, with no model call

    terminal/     everything printed, and everything read
        display       output; parse() is UI-agnostic on purpose
        ui            input: prompt box, completion, spinner, paste
        theme         the palette

    agent/        the gated graph and the model
        capabilities  the closed table of actions the model may call
        interrupt     Ctrl-C, against biomni's worker thread
        telemetry     optional in-process counters
        metering      prompt caching and usage accounting
        graph         GenpipeA1: A1's graph with the gate spliced into it

    dev/
        fakecluster   stand-ins for GenPipes, Slurm and the model

    cli.py        the command loop, the command table, and startup

THE BOUNDARY THAT MATTERS: only `agent/graph.py` and `cli.py` import biomni.
Everything above them is standard library and nothing else, which is what lets
most of the test suite run on any machine in about two seconds with no agent
stack, no API key and no cluster. Adding a heavy import to a module in the
first group is not a detail -- it takes CI with it. The workflow has a step
that checks exactly this.

The grammar the model is given as "software" is pipelines/genpipes.md, which
lives beside the code that reads it rather than at the repo root, so
cli.GRAMMAR_PATH resolves wherever the package is installed from.

Entry point:  python -m genpipe   (what start_agent.sh runs)
"""
