"""The gated graph and the model.

`graph` holds GenpipeA1: A1's LangGraph with the submission gate spliced into
it. Around it: `metering` (prompt caching and usage accounting), `capabilities`
(the closed table of actions the model may call), `interrupt` (Ctrl-C against
biomni's worker thread) and `telemetry` (optional in-process counters).

`graph` is one of the two modules in this package allowed to import biomni --
see the boundary note in genpipe/__init__.py. The other four are standard
library only. Import nothing here, so that importing the package does not drag
the agent stack in.
"""
