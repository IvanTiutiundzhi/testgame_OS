import unittest

from utils import Timer


class TimerTest(unittest.TestCase):
    def test_oneshot_timer_fires_once_and_stops(self):
        calls = []
        timer = Timer(100, lambda: calls.append("called"), oneshot=True)

        timer.update(101)
        timer.update(500)

        self.assertEqual(["called"], calls)
        self.assertFalse(timer.alive)


if __name__ == "__main__":
    unittest.main()
