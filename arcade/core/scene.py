from __future__ import annotations

import abc
import pygame


class Scene(abc.ABC):
    """Base class for all scenes."""

    def __init__(self, manager: "SceneManager"):
        self.manager = manager

    @abc.abstractmethod
    def handle_event(self, event: pygame.event.Event) -> None:
        ...

    @abc.abstractmethod
    def update(self, dt: float) -> None:
        ...

    @abc.abstractmethod
    def render(self, surface: pygame.surface.Surface) -> None:
        ...