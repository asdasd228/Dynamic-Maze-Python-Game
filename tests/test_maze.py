import unittest
from maze import Maze, FLOOR, WALL
from db_config import hash_password, check_password


class MazeTests(unittest.TestCase):
    def test_maze_has_path(self):
        for seed in range(10):
            maze = Maze(seed=seed)
            path = maze.find_shortest_path()
            self.assertEqual(path[0], maze.start)
            self.assertEqual(path[-1], maze.end)
            self.assertTrue(all(maze.walkable(*p) for p in path))

    def test_seed_reproducibility(self):
        self.assertEqual(Maze(seed=5).grid, Maze(seed=5).grid)

    def test_wall_does_not_block_exit(self):
        maze = Maze(seed=9)
        for _ in range(15):
            maze.add_random_wall(maze.start)
            self.assertTrue(maze.find_shortest_path())

    def test_reject_invalid_size(self):
        with self.assertRaises(ValueError):
            Maze(width=4)

    def test_shortest_path_minimal(self):
        maze = Maze(width=5, height=5, seed=3)
        path = maze.find_shortest_path()
        self.assertGreaterEqual(len(path) - 1, 4)
        self.assertEqual(len(path), len(set(path)))

    def test_password_hash(self):
        h = hash_password('a-good-password')
        self.assertTrue(check_password('a-good-password', h))
        self.assertFalse(check_password('wrong-password', h))

    def test_password_salt(self):
        self.assertNotEqual(hash_password('a-good-password'), hash_password('a-good-password'))


if __name__ == '__main__':
    unittest.main()
