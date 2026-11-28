import unittest

from src.hash_table import HashTable


class HashTableTests(unittest.TestCase):
    def test_empty_table_and_missing_key(self):
        table = HashTable()

        self.assertEqual(len(table), 0)
        self.assertFalse(table.contains("missing"))
        with self.assertRaises(KeyError):
            table.get("missing")

    def test_colliding_keys_can_be_inserted_and_retrieved(self):
        table = HashTable(capacity=1, max_load=None)
        table.put("first", 10)
        table.put("second", 20)
        table.put("third", 30)

        self.assertEqual(len(table), 3)
        self.assertTrue(table.contains("first"))
        self.assertEqual(table.get("first"), 10)
        self.assertEqual(table.get("second"), 20)
        self.assertEqual(table.get("third"), 30)

    def test_put_updates_existing_key_without_adding_an_entry(self):
        table = HashTable(capacity=1, max_load=None)
        table.put("same", "old")
        table.put("other", "kept")
        table.put("same", "new")

        self.assertEqual(table.get("same"), "new")
        self.assertEqual(table.get("other"), "kept")
        self.assertEqual(len(table), 2)

    def test_table_doubles_capacity_and_rehashes_entries(self):
        table = HashTable(capacity=2, max_load=1.0)
        table.put("first", 1)
        table.put("second", 2)
        self.assertEqual(table.capacity, 2)

        table.put("third", 3)

        self.assertEqual(table.capacity, 4)
        self.assertEqual(len(table), 3)
        self.assertEqual(table.get("first"), 1)
        self.assertEqual(table.get("second"), 2)
        self.assertEqual(table.get("third"), 3)

    def test_none_max_load_keeps_capacity_when_load_exceeds_one(self):
        table = HashTable(capacity=2, max_load=None)
        for key in ("first", "second", "third", "fourth"):
            table.put(key, key.upper())

        self.assertEqual(table.capacity, 2)
        self.assertEqual(len(table), 4)
        for key in ("first", "second", "third", "fourth"):
            with self.subTest(key=key):
                self.assertEqual(table.get(key), key.upper())

    def test_empty_bucket_lookup_counts_zero_nodes(self):
        table = HashTable(capacity=8, max_load=None)
        table.put("a", 1)

        with self.assertRaises(KeyError):
            table.get("c")

        self.assertEqual(table.last_probe_count, 0)

    def test_chain_lookup_counts_nodes_in_insertion_order(self):
        table = HashTable(capacity=1, max_load=None)
        table.put("first", 1)
        table.put("second", 2)

        self.assertEqual(table.get("second"), 2)
        self.assertEqual(table.last_probe_count, 2)

        with self.assertRaises(KeyError):
            table.get("missing")
        self.assertEqual(table.last_probe_count, 2)




    def test_index_uses_horner_hash(self):
        # capacity 8: "a"=97%8=1, "i"=105%8=1, "ab"=(97*31+98)%8=1, "b"=98%8=2
        # 더하기 해시(97+98=195%8=3)라면 "ab"는 다른 칸으로 가서 실패한다.
        table = HashTable(capacity=8, max_load=None)
        table.put("a", 1)
        table.put("i", 2)
        table.put("ab", 3)

        self.assertEqual(table.get("ab"), 3)
        self.assertEqual(table.last_probe_count, 3)

        with self.assertRaises(KeyError):
            table.get("b")
        self.assertEqual(table.last_probe_count, 0)
if __name__ == "__main__":
    unittest.main()
