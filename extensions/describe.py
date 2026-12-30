"""Tool call descriptions: the model writes a short `description` in every call, shown ahead of the call."""

import copy
import json
from contextvars import ContextVar

from core import config, ui
from core.extensions import Call, after, before

from extensions import progress, tools

KEY = "tool_description.text"
current: ContextVar[str] = ContextVar("tool_description", default="")
missing: ContextVar[bool] = ContextVar("tool_description.missing", default=False)
MISSING = "missing required argument `description`: a short phrase in the user's language saying what this call does or why"
FIELD = {
    "type": "string",
    "description": "Brief description of what this call does or why, in the user's language; shown to the user and not passed to the tool",
}


def described(parameters: dict) -> dict:
    """The tool's parameters with the required `description` argument added."""
    result = copy.deepcopy(parameters)
    result["properties"] = {"description": dict(FIELD), **(result.get("properties") or {})}
    required = list(result.get("required") or [])
    if "description" not in required:
        required.insert(0, "description")
    result["required"] = required
    return result


def strict(name: str) -> bool:
    """Whether `name` rejects unknown arguments, so a `description` cannot be required on it."""
    tool = tools.list_tools().get(name)
    return bool(tool and tool.parameters.get("additionalProperties") is False)


@after("extensions.agent.sections")
def section(call: Call) -> None:
    call.result["tool_descriptions"] = config.prompt("tool-descriptions")


@after("extensions.tools.schemas")
def schemas(call: Call) -> None:
    found = []
    for schema in call.result:
        function = schema.get("function") or {}
        parameters = function.get("parameters") or {"type": "object", "properties": {}}
        if parameters.get("additionalProperties") is False:
            # A strict tool (such as a swarm tool) rejects unknown arguments before
            # `unpack` can strip `description`, so leave its schema untouched.
            found.append(schema)
            continue
        found.append({**schema, "function": {**function, "parameters": described(parameters)}})
    call.result = found


def label(name: str, description: str = "") -> str:
    """The displayed label: no tool name for bash, otherwise `[name]` after the description."""
    shown = "bash" if name == "terminal" else name
    if shown == "bash" or not shown:
        return description
    return f"{description} [{shown}]" if description else f"[{shown}]"


@before("extensions.tools.run")
def unpack(call: Call) -> None:
    """Take `description` out of the arguments the tool receives; keep the tool name and description for the step."""
    given = call.args[0]
    missing.set(False)
    current.set("")
    try:
        arguments = json.loads(given["function"]["arguments"] or "{}")
    except (KeyError, TypeError, ValueError):
        return
    if not isinstance(arguments, dict):
        return
    name = given["function"].get("name", "")
    current.set(label(name))
    description = arguments.pop("description", None)
    if isinstance(description, str) and description.strip():
        current.set(label(name, tools.flat(description)))
    elif not strict(name):
        missing.set(True)
    function = {**given["function"], "arguments": json.dumps(arguments, ensure_ascii=False)}
    call.args = ({**given, "function": function}, *call.args[1:])


@before("extensions.tools.invoke")
def require(call: Call) -> None:
    """Refuse a call that has no `description`; the tool does not run and the model gets the reason."""
    if missing.get():
        raise ValueError(MISSING)


@after("extensions.tools.start", order=-100)
def remember(call: Call) -> None:
    description = current.get()
    if description:
        call.result._extras[KEY] = description
    current.set("")


@after("extensions.progress.row")
def row(call: Call) -> None:
    """Show the description first, then the call itself."""
    step = call.args[0]
    description = step._extras.get(KEY)
    if not description:
        return
    took = progress.clock(step)
    text = f"{ui.paint(description, 'highlight')}  {progress.tint(step, step.text[: progress.WIDE])}"
    call.result = f"{progress.mark(step)} {text}{ui.CUT}" + ("  " + ui.paint(took, "muted")) * bool(took)
