import unittest

from src.base62 import decode, encode


class Base62Tests(unittest.TestCase):
    def test_zero_encodes_as_zero(self):
        self.assertEqual(encode(0), "0")

    def test_alphabet_boundaries(self):
        self.assertEqual(encode(9), "9")
        self.assertEqual(encode(10), "a")
        self.assertEqual(encode(35), "z")
        self.assertEqual(encode(36), "A")
        self.assertEqual(encode(61), "Z")
        self.assertEqual(encode(62), "10")

    def test_round_trip(self):
        for value in (0, 1, 61, 62, 3844, 2**256):
            with self.subTest(value=value):
                self.assertEqual(decode(encode(value)), value)

    def test_decode_accepts_leading_zeroes(self):
        self.assertEqual(decode("000a"), 10)

    def test_encode_rejects_negative_values(self):
        with self.assertRaises(ValueError):
            encode(-1)

    def test_encode_rejects_non_integers(self):
        for value in (True, 1.5, "12"):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    encode(value)

    def test_decode_rejects_empty_or_invalid_strings(self):
        for value in ("", "a?", " 1"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    decode(value)

    def test_decode_rejects_non_strings(self):
        with self.assertRaises(TypeError):
            decode(12)


if __name__ == "__main__":
    unittest.main()
