"""Maze generation and routing without GUI dependencies."""
from collections import deque
from dataclasses import dataclass
import random

WALL = 1
FLOOR = 0


@dataclass
class Maze:
    width: int = 21
    height: int = 25
    seed: int | None = None

    def __post_init__(self):
        if self.width < 5 or self.height < 5 or self.width % 2 == 0 or self.height % 2 == 0:
            raise ValueError('Maze dimensions must be odd and >= 5')
        self._random = random.Random(self.seed)
        self.start = (1, 1)
        self.end = (self.width - 2, self.height - 2)
        self.added_walls = 0
        self.alternative_paths = 0
        self.generate()

    def generate(self):
        """Randomized Prim's algorithm, then a small number of extra loops."""
        self.grid = [[WALL] * self.width for _ in range(self.height)]
        self.grid[1][1] = FLOOR
        frontier = []

        def offer(x, y):
            for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                xx, yy = x + dx, y + dy
                if 1 <= xx < self.width - 1 and 1 <= yy < self.height - 1 and self.grid[yy][xx] == WALL:
                    frontier.append((x, y, xx, yy))

        offer(1, 1)
        while frontier:
            i = self._random.randrange(len(frontier))
            x, y, xx, yy = frontier.pop(i)
            if self.grid[yy][xx] == FLOOR:
                continue
            self.grid[(y + yy) // 2][(x + xx) // 2] = FLOOR
            self.grid[yy][xx] = FLOOR
            offer(xx, yy)
        self.grid[self.end[1]][self.end[0]] = FLOOR
        self.create_alternative_paths()

    def create_alternative_paths(self, count: int | None = None):
        """Open a few interior walls between existing corridors to create loops."""
        candidates = []
        for y in range(1, self.height - 1):
            for x in range(1, self.width - 1):
                if self.grid[y][x] != WALL:
                    continue
                if (self.grid[y][x - 1] == FLOOR and self.grid[y][x + 1] == FLOOR) or (self.grid[y - 1][x] == FLOOR and self.grid[y + 1][x] == FLOOR):
                    candidates.append((x, y))
        self._random.shuffle(candidates)
        opened = min(len(candidates), count if count is not None else max(2, self.width * self.height // 110))
        for x, y in candidates[:opened]:
            self.grid[y][x] = FLOOR
        self.alternative_paths = opened

    def in_bounds(self, x, y):
        return 0 <= x < self.width and 0 <= y < self.height

    def walkable(self, x, y):
        return self.in_bounds(x, y) and self.grid[y][x] == FLOOR

    def neighbors(self, x, y):
        for dx, dy in ((0, -1), (1, 0), (0, 1), (-1, 0)):
            if self.walkable(x + dx, y + dy):
                yield (x + dx, y + dy)

    def find_shortest_path(self, start=None, end=None):
        start, end = start or self.start, end or self.end
        if not (self.walkable(*start) and self.walkable(*end)):
            return []
        pending = deque([start]); previous = {start: None}
        while pending:
            current = pending.popleft()
            if current == end:
                path = []
                while current is not None:
                    path.append(current); current = previous[current]
                return path[::-1]
            for point in self.neighbors(*current):
                if point not in previous:
                    previous[point] = current
                    pending.append(point)
        return []

    def add_random_wall(self, player_position):
        """Change one dead-end/corridor cell without blocking player->exit route."""
        cells = [(x, y) for y in range(1, self.height - 1) for x in range(1, self.width - 1)
                 if self.grid[y][x] == FLOOR and (x, y) not in (self.start, self.end, player_position)]
        self._random.shuffle(cells)
        for x, y in cells:
            self.grid[y][x] = WALL
            if self.find_shortest_path(player_position, self.end):
                self.added_walls += 1
                return True
            self.grid[y][x] = FLOOR
        return False
