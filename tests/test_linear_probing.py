import unittest

from src.linear_probing import LinearProbingTable


class LinearProbingTableTests(unittest.TestCase):
    def test_collisions_probe_subsequent_slots(self):
        table = LinearProbingTable(capacity=8)
        table.put("a", "first")
        table.put("i", "second")

        self.assertEqual(table.capacity, 8)
        self.assertEqual(len(table), 2)
        self.assertEqual(table.get("a"), "first")
        self.assertEqual(table.last_probe_count, 1)
        self.assertEqual(table.get("i"), "second")
        self.assertEqual(table.last_probe_count, 2)
        self.assertTrue(table.contains("i"))
        self.assertEqual(table.last_probe_count, 2)

    def test_probe_wraps_from_last_slot_to_zero(self):
        table = LinearProbingTable(capacity=5)
        table.put("c", "last-slot")  # ord("c") % 5 == 4
        table.put("h", "wrapped-slot")  # ord("h") % 5 == 4

        self.assertEqual(table.get("c"), "last-slot")
        self.assertEqual(table.last_probe_count, 1)
        self.assertEqual(table.get("h"), "wrapped-slot")
        self.assertEqual(table.last_probe_count, 2)

    def test_horner_hash_places_keys_in_same_probe_sequence(self):
        table = LinearProbingTable(capacity=8)
        table.put("a", 1)
        table.put("i", 2)
        table.put("ab", 3)

        self.assertEqual(table.get("ab"), 3)
        self.assertEqual(table.last_probe_count, 3)

    def test_missing_key_stops_at_first_empty_slot(self):
        table = LinearProbingTable(capacity=8)
        table.put("a", 1)

        self.assertFalse(table.contains("b"))
        self.assertEqual(table.last_probe_count, 1)

        with self.assertRaises(KeyError):
            table.get("i")  # Same starting slot as "a", followed by an empty slot.
        self.assertEqual(table.last_probe_count, 2)

    def test_updating_existing_key_does_not_consume_a_slot(self):
        table = LinearProbingTable(capacity=2)
        table.put("a", "old")
        table.put("b", "other")
        table.put("a", "new")

        self.assertEqual(len(table), 2)
        self.assertEqual(table.capacity, 2)
        self.assertEqual(table.last_probe_count, 1)
        self.assertEqual(table.get("a"), "new")
        self.assertEqual(table.get("b"), "other")

    def test_inserting_new_key_into_full_table_raises_overflow(self):
        table = LinearProbingTable(capacity=2)
        table.put("a", 1)
        table.put("b", 2)

        with self.assertRaises(OverflowError):
            table.put("c", 3)

        self.assertEqual(len(table), 2)
        self.assertEqual(table.capacity, 2)
        self.assertEqual(table.get("a"), 1)
        self.assertEqual(table.get("b"), 2)

    def test_missing_key_in_full_table_checks_every_slot(self):
        table = LinearProbingTable(capacity=3)
        for key in ("a", "d", "g"):
            table.put(key, key.upper())

        with self.assertRaises(KeyError):
            table.get("j")

        self.assertEqual(table.last_probe_count, table.capacity)
        self.assertEqual(len(table), table.capacity)


if __name__ == "__main__":
    unittest.main()
