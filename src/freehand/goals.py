"""The objective belongs to the session; only an active goal drives follow-up turns."""
from __future__ import annotations

import json
import threading
from pathlib import Path

from freehand import session
from freehand.runtime.agent import Agent

DESCRIPTION = "Work toward a session goal across turns"
HINT = "<objective> | edit <objective> | pause | resume | clear"
CONTINUE = "Continue working toward the active goal."


class Goals:
    def __init__(self, path: Path, agent: Agent) -> None:
        self.path = path / ".state" / "goal.json"
        self.lock = threading.RLock()
        agent.update_goal = self.update
        agent.goal_active = self.active

    def read(self) -> dict[str, str]:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}

    def active(self) -> bool:
        return self.read().get("status") == "active"

    def update(self, status: str) -> str:
        with self.lock:
            goal = self.read()
            if goal.get("status") != "active":
                return "No active goal to update."
            session._atomic_write_json(self.path, {**goal, "status": status})
            return f"Goal {status}."

    def context(self, text: str) -> str:
        goal = self.read()
        if goal.get("status") != "active":
            return text
        return (f"Active session goal: {json.dumps(goal['objective'], ensure_ascii=False)}\n"
                "Work toward it across turns. Use update_goal to record completion once verified, or to stop "
                "if you cannot make further progress without the user or a change outside your control.\n\n" + text)

    def command(self, arg: str, *, busy: bool, problem: str | None = None) -> tuple[str, bool]:
        """Return a local response and whether to start a model turn."""
        action, *rest = arg.split(maxsplit=1) or [""]
        with self.lock:
            goal = self.read()
            if not action:
                return (f"Goal ({goal['status']}): {goal['objective']}" if goal else f"No goal. /goal {HINT}", False)
            if action == "clear" and not rest:
                self.path.unlink(missing_ok=True)
                return "Goal cleared.", False
            if action == "pause" and not rest:
                return self.update("paused"), False
            if busy:
                return "Pause or stop the running turn before starting or editing a goal.", False
            if action == "resume" and not rest:
                if not goal or goal["status"] == "complete":
                    return "No unfinished goal to resume.", False
                objective = goal["objective"]
            elif action == "edit":
                if not goal or not rest:
                    return "Use /goal edit <objective> with an existing goal.", False
                objective = rest[0]
            else:
                objective = arg
            if len(objective) > 4000:
                return "A goal must be at most 4000 characters.", False
            status = goal["status"] if action == "edit" and goal["status"] in {"paused", "blocked"} else "active"
            if status == "active" and problem:
                return problem, False
            session._atomic_write_json(self.path, {"objective": objective, "status": status})
            return f"Goal ({status}): {objective}", status == "active"
