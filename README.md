# a0lite-tool-descriptions

A0 Lite plugin: every tool call must carry a short `description` — a phrase in the user's language saying what this call does or why it is made — and that description is shown ahead of the call in the chat.

## What it does

- Adds a required `description` string argument to the schema of every tool except those with a strict schema (`additionalProperties: false`, such as swarm tools, which reject unknown arguments), and puts a `<tool_descriptions>` section into the system prompt asking the model to fill it where the schema has it.
- Shows only the description for `terminal` (`bash`); for other tools, appends the actual tool name in square brackets after the description. For MCP this is the full `mcp_<server>_<tool>` name. The name is added by the plugin, including for strict-schema tools without a description.
- Takes `description` out of the arguments before the tool receives them, so the tool does not see it.
- Refuses a call without a description before the tool runs (for strict-schema tools the description is optional, but is still stripped and shown when given): the model gets `missing required argument 'description': ...` and the tool is not executed.
- Keeps the tool name and description for the step and renders the progress row as `<description>  <call>` for `terminal`, and `<description> [<tool>]  <call>` for other tools (or `[<tool>]  <call>` when there is no description), with the label highlighted.
- Note that the full call arguments (including `description`) remain in the conversation history as the model sent them; the description costs about 10 tokens per call.
- Uses the extension hooks `extensions.agent.sections`, `extensions.tools.schemas`, `extensions.tools.run`, `extensions.tools.invoke`, `extensions.tools.start` and `extensions.progress.row`; no changes to A0 Lite are needed and only the Python standard library is used.

## Install

```text
/plugins check cucumberian/a0lite-tool-descriptions
/plugins install cucumberian/a0lite-tool-descriptions
/reload
```

The plugin ID after installation is `cucumberian/a0lite_tool_descriptions`.

## Files

- `plugin.json` — plugin manifest.
- `plugin.yaml` — index metadata for the Agent Zero plugin index.
- `extensions/describe.py` — the extension.
- `prompts/tool-descriptions.md` — the system prompt section.

## License

MIT

[![A0 Lite Plugin](https://api.agent-zero.ai/lite/plugins/badge.svg?repo=cucumberian/a0lite-tool-descriptions)](https://www.agent-zero.ai/p/lite/plugins/?repo=cucumberian/a0lite-tool-descriptions)
