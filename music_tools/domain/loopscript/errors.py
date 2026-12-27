"""The one error a script can raise, carrying where it went wrong."""


class ScriptError(Exception):
    """A script that cannot be read or resolved: line, column and why.

    The message is the interface — it is what the player sees under the text
    they are typing — so it reads like the CLI's: what was wrong, and what is
    there instead.
    """

    def __init__(self, message: str, *, line: int, column: int) -> None:
        self.message = message
        self.line = line
        self.column = column
        super().__init__(f"line {line}, column {column}: {message}")
