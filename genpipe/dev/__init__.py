"""Dev mode.

`fakecluster` puts stand-ins for GenPipes, Slurm and the model at the front of
PATH, so the whole app can be driven with no cluster, no allocation, no API key
and no cost. Everything downstream runs unmodified.

Standard library only. Import nothing here.
"""
