"""What may be submitted, and how a proposal changes before it is.

`rules` is the gate itself -- pure functions over command text answering the
one question that matters: does this submit to a scheduler? The rest is what
happens to a proposal that is being held: `modify` validates a change, `mirror`
renders the command back as flag-shaped rows, `override` writes the one ini
this tool writes, `diagnosis` is the /diagnose answer contract, and `relaunch`
turns a diagnosis into a prepared retry without a model call.

Standard library only. Import nothing here.
"""
