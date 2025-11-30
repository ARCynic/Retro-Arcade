import pygame

from arcade.core.scene_manager import SceneManager
from arcade.scenes.start_menu import StartMenuScene

WINDOW_WIDTH = 1200
WINDOW_HEIGHT = 900
FPS = 60


def main() -> None:
    pygame.init()

    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("Retro Arcade")
    pygame.mouse.set_visible(False)  # we draw our own cursor
    clock = pygame.time.Clock()

    manager = SceneManager()
    manager.push(StartMenuScene(manager, (WINDOW_WIDTH, WINDOW_HEIGHT)))

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            else:
                manager.handle_event(event)

        manager.update(dt)
        manager.render(screen)
        pygame.display.flip()

        if manager.current() is None:
            running = False

    pygame.quit()


if __name__ == "__main__":
    main()