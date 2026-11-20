# Adding a tool

1. Put the logic in the module that owns the concern, or add one. Keep the
   dependency direction intact ([architecture.md](architecture.md) § The
   package).
2. Return a dataclass with a `to_dict`, or a pydantic model. Report anything
   the caller may need to act on as `Issue`s, not as prose in a message.
3. Add the command: [tools.md](tools.md) § Adding a command.
4. If it settles a question, record it in the specification: Key decisions for
   an accepted decision, Working assumptions for a provisional one.
