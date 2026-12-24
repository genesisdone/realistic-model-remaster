# For AI agents

Read [SKILL.md](SKILL.md) first. It holds the work order and the rules, and links to the detailed guides.

Before you make a part, a screw or a finish, see whether it exists: `python remaster.py have WORDS`. When your model is finished, send the changed `library/parts.json` and `library/fasteners.json` along, so the next one can use them.

When a fault turns up that the checks missed, teach the checks to catch it before you repair the model: [how](guide/checks.md#every-mistake-becomes-a-check).

First time on this computer: `python remaster.py setup`. If it reports missing Python packages or no Blender, ask the user before installing anything.
