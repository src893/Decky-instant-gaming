import re
from dataclasses import dataclass, field
from functools import cache
from urllib.parse import urlsplit

RULE_KEYS = ("allow", "disallow")
WILDCARD_AGENT = "*"


@cache
def _compile(path: str) -> re.Pattern[str]:
    anchored = path.endswith("$")
    body = re.escape(path.removesuffix("$")).replace(r"\*", ".*")
    return re.compile(body + ("$" if anchored else ""))


@dataclass(frozen=True, slots=True)
class Rule:
    allow: bool
    path: str

    def matches(self, target: str) -> bool:
        return _compile(self.path).match(target) is not None


@dataclass(slots=True)
class Group:
    agents: set[str] = field(default_factory=set)
    rules: list[Rule] = field(default_factory=list)


class GroupCollector:
    def __init__(self) -> None:
        self.groups: list[Group] = []
        self._collecting_agents = False

    def feed(self, key: str, value: str) -> None:
        if key == "user-agent":
            self._add_agent(value)
        elif key in RULE_KEYS and self.groups:
            self._add_rule(key, value)

    def _add_agent(self, value: str) -> None:
        if not self._collecting_agents:
            self.groups.append(Group())
        self.groups[-1].agents.add(value.lower())
        self._collecting_agents = True

    def _add_rule(self, key: str, value: str) -> None:
        if value:
            self.groups[-1].rules.append(Rule(key == "allow", value))
        self._collecting_agents = False


def _fields(text: str) -> list[tuple[str, str]]:
    pairs = []
    for raw in text.splitlines():
        key, separator, value = raw.split("#", 1)[0].partition(":")
        if separator:
            pairs.append((key.strip().lower(), value.strip()))
    return pairs


def parse_groups(text: str) -> list[Group]:
    collector = GroupCollector()
    for key, value in _fields(text):
        collector.feed(key, value)
    return collector.groups


def _target(url: str) -> str:
    parts = urlsplit(url)
    return parts.path + (f"?{parts.query}" if parts.query else "")


class RobotsPolicy:
    def __init__(self, agent: str) -> None:
        self._token = agent.partition("/")[0].split(maxsplit=1)[0].lower()
        self._rules: list[Rule] | None = None

    @property
    def loaded(self) -> bool:
        return self._rules is not None

    def load(self, text: str) -> None:
        groups = parse_groups(text)
        specific = [g for g in groups if self._token in g.agents]
        chosen = specific or [g for g in groups if WILDCARD_AGENT in g.agents]
        self._rules = [rule for group in chosen for rule in group.rules]

    def allowed(self, url: str) -> bool:
        if self._rules is None:
            return False
        target = _target(url)
        hits = [rule for rule in self._rules if rule.matches(target)]
        if not hits:
            return True
        return max(hits, key=lambda rule: (len(rule.path), rule.allow)).allow
