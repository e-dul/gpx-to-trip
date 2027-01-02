"""The steps: a planning command's work without the command line (D-102).

A step takes the run and typed values, reads the documents it needs, calls the
core, writes its own document and returns the ``Result``. It parses no
arguments and prints nothing, so a command and any other caller run the same
one.
"""
