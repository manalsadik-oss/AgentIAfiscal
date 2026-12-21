import asyncio
import inspect
import sys
import unittest
import python314_compat


class Python314CompatibilityTests(unittest.TestCase):
    @unittest.skipUnless(sys.version_info >= (3, 14), "Python 3.14 compatibility")
    def test_asyncio_coroutine_check_uses_inspect_implementation(self):
        self.assertIs(asyncio.iscoroutinefunction, inspect.iscoroutinefunction)


if __name__ == "__main__":
    unittest.main()
