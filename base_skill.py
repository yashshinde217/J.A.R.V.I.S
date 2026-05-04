"""
J.A.R.V.I.S. Skill Prototype - base_skill.py
Phase 3: The Library
All skills must inherit from JarvisSkill and implement name, description, execute().
"""

from abc import ABC, abstractmethod
from typing import Any


class JarvisSkill(ABC):
    """
    Base class for every J.A.R.V.I.S. skill module.

    To create a skill:
      1. Drop a .py file into the /skills directory
      2. Define a class that inherits JarvisSkill
      3. Implement name, description, and execute()
      4. J.A.R.V.I.S. registers it automatically — no restart needed
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """Unique snake_case identifier. e.g. 'system_info'"""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """
        One-sentence description injected into the Brain's system prompt.
        Tell the Brain WHEN to use this skill and WHAT it returns.
        e.g. 'Returns Windows disk space, RAM usage, and CPU stats.'
        """
        ...

    @abstractmethod
    def execute(self, **kwargs) -> Any:
        """
        Runs the skill logic.
        - Accept optional kwargs for parameterised skills
        - Always return a JSON-serialisable value (dict, list, str, etc.)
        - Raise exceptions freely — skill_loader catches and reports them
        """
        ...

    def to_manifest(self) -> dict:
        """Returns a dict summary used by the loader and Brain prompt."""
        return {
            "name": self.name,
            "description": self.description,
            "class": self.__class__.__name__,
        }
