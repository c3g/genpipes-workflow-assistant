"""What GenPipes is, and reading a request against it.

`slots` is the table of what each pipeline and protocol requires; `usage`
parses `genpipes <pipeline> --help`; `readset` builds a readset file from
filenames alone; `intake` reads a person's request against slots and finds the
candidate files on disk.

The two data files live here beside the code that reads them, so they resolve
wherever the package is installed from:

    genpipes.md           the grammar document handed to the model
    genpipes_facts.json   generated from a real install by tools/genpipes_facts.py

Standard library only. Import nothing here.
"""
