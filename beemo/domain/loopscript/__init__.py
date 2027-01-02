"""Loop scripts: a small language for practice loops, parsed and compiled.

Text goes through `tokens` and `parse` into a `Script`, needing no score, then
`compile_script` resolves it against a `Score` and a set's track names into a
`Timeline` — a flat list of clips with a level per track. Nothing here knows
about audio. The language is specified in `openspec/specs/loop-scripts/`.
"""

from beemo.domain.loopscript.compile import compile_script
from beemo.domain.loopscript.errors import ScriptError
from beemo.domain.loopscript.parse import Script, parse
from beemo.domain.loopscript.timeline import Clip, Timeline

__all__ = ["Clip", "Script", "ScriptError", "Timeline", "compile_script", "parse"]
