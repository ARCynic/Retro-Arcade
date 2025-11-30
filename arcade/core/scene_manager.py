from __future__ import annotations

from typing import List, Optional

from .scene import Scene


class SceneManager:
    """Stack-based scene manager."""

    def __init__(self) -> None:
        self._stack: List[Scene] = []

    def push(self, scene: Scene) -> None:
        self._stack.append(scene)

    def pop(self) -> None:
        if self._stack:
            self._stack.pop()

    def replace(self, scene: Scene) -> None:
        self.pop()
        self.push(scene)

    def current(self) -> Optional[Scene]:
        return self._stack[-1] if self._stack else None

    def handle_event(self, event) -> None:
        scene = self.current()
        if scene is not None:
            scene.handle_event(event)

    def update(self, dt: float) -> None:
        scene = self.current()
        if scene is not None:
            scene.update(dt)

    def render(self, surface) -> None:
        scene = self.current()
        if scene is not None:
            scene.render(surface)