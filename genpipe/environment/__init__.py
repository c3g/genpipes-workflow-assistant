"""The machine the app runs on.

`settings` reads back the .env file the app itself writes; `preflight` checks
what GenPipes will need before anything reaches Slurm -- RAP_ID blocks a
submission, JOB_MAIL only warns.

Standard library only. Import nothing here.
"""
