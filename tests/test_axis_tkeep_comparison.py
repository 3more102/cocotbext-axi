import unittest

from cocotbext.axi import AxiStreamFrame


class TestAxisTkeepComparison(unittest.TestCase):
    def test_scalar_and_uniform_list(self):
        for value in (0, 1, False, True):
            for n in (1, 2, 5, 16):
                with self.subTest(value=value, n=n):
                    a = AxiStreamFrame(bytes(range(n)), tkeep=value)
                    b = AxiStreamFrame(bytes(range(n)), tkeep=[value]*n)
                    self.assertEqual(a, b)
                    self.assertEqual(b, a)

    def test_nonuniform_list_and_payload_mismatch(self):
        scalar = AxiStreamFrame(b"abc", tkeep=1)
        self.assertNotEqual(scalar, AxiStreamFrame(b"abc", tkeep=[1, 0, 1]))
        self.assertNotEqual(AxiStreamFrame(b"abc", tkeep=[1, 0, 1]), scalar)
        self.assertNotEqual(scalar, AxiStreamFrame(b"abx", tkeep=[1, 1, 1]))

    def test_wildcard_and_existing_exact_lists(self):
        self.assertEqual(AxiStreamFrame(b"abc", tkeep=None),
                         AxiStreamFrame(b"abc", tkeep=[0, 1, 0]))
        self.assertEqual(AxiStreamFrame(b"abc", tkeep=[0, 1, 0]),
                         AxiStreamFrame(b"abc", tkeep=[0, 1, 0]))
        self.assertNotEqual(AxiStreamFrame(b"abc", tkeep=[0, 1, 0]),
                            AxiStreamFrame(b"abc", tkeep=[0, 1, 1]))
        self.assertNotEqual(AxiStreamFrame(b"abc", tkeep=1, tid=1),
                            AxiStreamFrame(b"abc", tkeep=[1, 1, 1], tid=2))
