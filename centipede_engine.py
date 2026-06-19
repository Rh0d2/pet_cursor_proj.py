import pygame
import math
import sys
from abc import ABC, abstractmethod

# --- Constants ---
WIDTH, HEIGHT = 1000, 800
BG_COLOR = (5, 5, 5)
BONE_COLOR = (240, 240, 245)
FPS = 60


class SpineSegment:
    """Represents a single segment of the centipede's spine."""

    def __init__(self, x: float, y: float, length: float, index: int, total_segments: int):
        self.__x = x
        self.__y = y
        self.length = length
        self.index = index
        self.total_segments = total_segments
        self.angle = 0.0
        self.width = max(1, 8 - (index * 0.06))

    @property
    def x(self) -> float:
        return self.__x

    @property
    def y(self) -> float:
        return self.__y

    def set_position(self, x: float, y: float) -> None:
        self.__x = x
        self.__y = y

    def follow(self, target_x: float, target_y: float, time_tick: int) -> None:
        dx = target_x - self.__x
        dy = target_y - self.__y
        self.angle = math.atan2(dy, dx)

        wave = math.sin(time_tick * 0.05 - self.index * 0.4) * 0.15
        self.angle += wave

        self.__x = target_x - math.cos(self.angle) * self.length
        self.__y = target_y - math.sin(self.angle) * self.length


class CreatureFeature(ABC):
    """Abstract base class for anatomical features."""

    def __init__(self, segment: SpineSegment):
        self.segment = segment

    @abstractmethod
    def render(self, surface: pygame.Surface, time_tick: int) -> None:
        pass


class CentipedeLegPair(CreatureFeature):
    """A single leg on one side of a spine segment."""

    def __init__(self, segment: SpineSegment, side_flip: int = 1):
        super().__init__(segment)
        self.side_flip = side_flip

    def render(self, surface: pygame.Surface, time_tick: int) -> None:
        x, y = self.segment.x, self.segment.y
        base_angle = self.segment.angle + (math.pi / 2) * self.side_flip
        wave_offset = (time_tick * 0.15) - (self.segment.index * 0.4)

        if self.side_flip == -1:
            wave_offset += math.pi

        swing = math.sin(wave_offset) * 0.2
        leg_angle = base_angle + swing

        j1x = x + math.cos(leg_angle) * 14
        j1y = y + math.sin(leg_angle) * 14

        bend = (math.pi / 3) + (math.cos(wave_offset) * 0.15)
        flex_angle = leg_angle + bend * self.side_flip

        j2x = j1x + math.cos(flex_angle) * 12
        j2y = j1y + math.sin(flex_angle) * 12

        pygame.draw.line(surface, BONE_COLOR, (x, y), (j1x, j1y), 2)
        pygame.draw.line(surface, BONE_COLOR, (j1x, j1y), (j2x, j2y), 1)


class AntennaePair(CreatureFeature):
    """A pair of antennae attached to the head segment."""

    def render(self, surface: pygame.Surface, time_tick: int) -> None:
        x, y = self.segment.x, self.segment.y
        twitch = math.sin(time_tick * 0.08) * 0.1

        for side in (1, -1):
            angle = self.segment.angle + (0.4 * side) + twitch
            ax1 = x + math.cos(angle) * 25
            ay1 = y + math.sin(angle) * 25
            ax2 = ax1 + math.cos(angle + (0.2 * side)) * 20
            ay2 = ay1 + math.sin(angle + (0.2 * side)) * 20

            pygame.draw.line(surface, BONE_COLOR, (x, y), (ax1, ay1), 2)
            pygame.draw.line(surface, BONE_COLOR, (ax1, ay1), (ax2, ay2), 1)


class Centipede:
    """Encapsulates the centipede: spine, anatomy, movement, and rendering."""

    NUM_SEGMENTS = 100
    SEG_LENGTH = 6
    SPEED = 4
    MOUSE_DEADZONE = 10
    HEAD_TURN_SPEED = 0.1

    def __init__(self):
        self._spine = [
            SpineSegment(
                WIDTH // 2, HEIGHT // 2,
                self.SEG_LENGTH, i, self.NUM_SEGMENTS
            )
            for i in range(self.NUM_SEGMENTS)
        ]
        self._anatomy = self._build_anatomy()
        self._time_tick = 0

    def _build_anatomy(self) -> list[CreatureFeature]:
        features: list[CreatureFeature] = [AntennaePair(self._spine[0])]
        for i in range(3, self.NUM_SEGMENTS - 3):
            features.append(CentipedeLegPair(self._spine[i], 1))
            features.append(CentipedeLegPair(self._spine[i], -1))
        return features

    def update(self, mouse_pos: tuple[int, int], mouse_in_window: bool) -> None:
        if mouse_in_window:
            self._follow_mouse(mouse_pos)
        else:
            self._wander()
        self._propagate_spine()
        self._time_tick += 1

    def _follow_mouse(self, mouse_pos: tuple[int, int]) -> None:
        head = self._spine[0]
        mx, my = mouse_pos
        dx, dy = mx - head.x, my - head.y

        target_angle = math.atan2(dy, dx)
        angle_diff = (target_angle - head.angle + math.pi) % (2 * math.pi) - math.pi
        head.angle += angle_diff * self.HEAD_TURN_SPEED

        if math.hypot(dx, dy) > self.MOUSE_DEADZONE:
            head.set_position(
                head.x + math.cos(head.angle) * self.SPEED,
                head.y + math.sin(head.angle) * self.SPEED,
            )

    def _wander(self) -> None:
        head = self._spine[0]
        head.angle += math.sin(self._time_tick * 0.02) * 0.03
        speed = self.SPEED - 1
        head.set_position(
            (head.x + math.cos(head.angle) * speed) % WIDTH,
            (head.y + math.sin(head.angle) * speed) % HEIGHT,
        )

    def _propagate_spine(self) -> None:
        for i in range(1, self.NUM_SEGMENTS):
            self._spine[i].follow(
                self._spine[i - 1].x,
                self._spine[i - 1].y,
                self._time_tick,
            )

    def render(self, surface: pygame.Surface) -> None:
        for feature in self._anatomy:
            feature.render(surface, self._time_tick)
        for seg in self._spine:
            pygame.draw.circle(
                surface, BONE_COLOR,
                (int(seg.x), int(seg.y)),
                int(seg.width),
            )


class Game:
    """Manages the pygame window, event loop, and simulation."""

    def __init__(self):
        pygame.init()
        self._screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Procedural Centipede - Mouse Attraction")
        self._clock = pygame.time.Clock()
        self._centipede = Centipede()

    def run(self) -> None:
        while True:
            self._handle_events()
            self._update()
            self._render()
            self._clock.tick(FPS)

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

    def _update(self) -> None:
        mx, my = pygame.mouse.get_pos()
        mouse_in_window = (
            pygame.mouse.get_focused()
            and 0 < mx < WIDTH
            and 0 < my < HEIGHT
        )
        self._centipede.update((mx, my), mouse_in_window)

    def _render(self) -> None:
        self._screen.fill(BG_COLOR)
        self._centipede.render(self._screen)
        pygame.display.flip()