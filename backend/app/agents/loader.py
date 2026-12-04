"""Parse agents.md / skills.md into the effective agent roster."""
import re
from dataclasses import dataclass, field
from pathlib import Path

DIR = Path(__file__).parent
FIELD = re.compile(r"^\*\*(Description|Keywords|Enabled|Prompt):\*\*\s*(.*)$")


@dataclass
class AgentDef:
    name: str
    description: str = ""
    keywords: list[str] = field(default_factory=list)
    enabled: bool = True
    prompt: str = ""
    skills: list[str] = field(default_factory=list)


def _sections(text: str):
    cur, lines = None, []
    for line in text.splitlines():
        m = re.match(r"^##\s+(\S+)\s*$", line)
        if m:
            if cur:
                yield cur, lines
            cur, lines = m.group(1), []
        elif cur:
            lines.append(line)
    if cur:
        yield cur, lines


def load_skills(path: Path | None = None) -> dict[str, list[str]]:
    p = path or DIR / "skills.md"
    out = {}
    for name, lines in _sections(p.read_text(encoding="utf-8")):
        out[name] = [l[2:].strip() for l in lines if l.startswith("- ")]
    return out


def load_agents(path: Path | None = None, skills_path: Path | None = None) -> dict[str, AgentDef]:
    p = path or DIR / "agents.md"
    skills = load_skills(skills_path)
    agents: dict[str, AgentDef] = {}
    for name, lines in _sections(p.read_text(encoding="utf-8")):
        a = AgentDef(name=name, skills=skills.get(name, []))
        last = None
        for line in lines:
            m = FIELD.match(line)
            if m:
                last, val = m.group(1), m.group(2).strip()
                if last == "Description":
                    a.description = val
                elif last == "Keywords":
                    a.keywords = [k.strip() for k in val.split(",") if k.strip()]
                elif last == "Enabled":
                    a.enabled = val.lower() == "true"
                elif last == "Prompt":
                    a.prompt = val
            elif last == "Prompt" and line.strip():
                a.prompt += "\n" + line.strip()
        agents[name] = a
    return agents
