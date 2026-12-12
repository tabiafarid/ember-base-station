import copy
import contextlib
import os
import sqlite3
import tempfile
import unittest

import database

# Point the app at a throwaway database before it is imported,
# so the tests never touch the real ember.db
temp_dir = tempfile.mkdtemp()
database.DATABASE = os.path.join(temp_dir, "test.db")

import app  # noqa: E402
from packet import encode, FIRE, HEARTBEAT, SYNC  # noqa: E402

ORIGINAL_NODES = copy.deepcopy(app.nodes)


@contextlib.contextmanager
def connect(path=None):
    """Open the database, commit, and always close it afterwards."""
    connection = sqlite3.connect(path or database.DATABASE)
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def find_node(node_id):
    return next((n for n in app.nodes if n["id"] == node_id), None)


def count_readings():
    with connect() as connection:
        return connection.execute("SELECT COUNT(*) FROM readings").fetchone()[0]


class TestHandlePacket(unittest.TestCase):

    def setUp(self):
        # Start every test from the same state
        app.nodes[:] = copy.deepcopy(ORIGINAL_NODES)
        app.recent_packets.clear()
        with connect() as connection:
            connection.execute("DELETE FROM readings")

    def test_fire_packet_updates_node(self):
        app.handle_packet(encode(FIRE, 2, 3, 1, 45.5, 300, 20, 3.8, age_ms=4000))
        node = find_node(3)
        self.assertEqual(node["temp"], 45.5)
        self.assertEqual(node["gas"], 300)
        self.assertEqual(node["humidity"], 20)
        self.assertEqual(node["battery"], 3.8)
        self.assertEqual(node["hops"], 2)
        self.assertIn("last_seen", node)
        self.assertAlmostEqual(node["triggered_at"], node["last_seen"] - 4, places=3)

    def test_heartbeat_does_not_set_trigger_time(self):
        app.handle_packet(encode(HEARTBEAT, 1, 3, 1, 15, 50, 60, 3.9))
        node = find_node(3)
        self.assertEqual(node["temp"], 15)
        self.assertNotIn("triggered_at", node)

    def test_reading_is_saved_to_database(self):
        app.handle_packet(encode(FIRE, 2, 3, 7, 45.5, 300, 20, 3.8))
        with connect() as connection:
            row = connection.execute(
                "SELECT node_id, temperature, humidity, battery_voltage, "
                "gas_index, message_type, sequence, hops FROM readings"
            ).fetchone()
        self.assertEqual(row, (3, 45.5, 20, 3.8, 300, "fire", 7, 2))

    def test_duplicate_is_ignored(self):
        raw = encode(FIRE, 2, 3, 1, 45, 300, 20, 3.8)
        self.assertTrue(app.handle_packet(raw))
        self.assertFalse(app.handle_packet(raw))
        self.assertEqual(count_readings(), 1)

    def test_same_packet_via_different_route_is_still_a_duplicate(self):
        # Relays change the hop level, but it's the same packet
        app.handle_packet(encode(FIRE, 1, 3, 1, 45, 300, 20, 3.8))
        self.assertFalse(app.handle_packet(encode(FIRE, 4, 3, 1, 45, 300, 20, 3.8)))

    def test_new_sequence_number_is_not_a_duplicate(self):
        app.handle_packet(encode(FIRE, 2, 3, 1, 45, 300, 20, 3.8))
        self.assertTrue(app.handle_packet(encode(FIRE, 2, 3, 2, 50, 320, 18, 3.8)))
        self.assertEqual(find_node(3)["temp"], 50)

    def test_sync_packet_only_updates_last_seen(self):
        old_temp = find_node(5)["temp"]
        app.handle_packet(encode(SYNC, 1, 5, 0, 0, 0, 0, 2.8))
        node = find_node(5)
        self.assertEqual(node["temp"], old_temp)
        self.assertIn("last_seen", node)
        self.assertEqual(count_readings(), 0)

    def test_bad_packet_raises(self):
        with self.assertRaises(ValueError):
            app.handle_packet(b"\x01\x02")


class TestPacketEndpoint(unittest.TestCase):

    def setUp(self):
        app.nodes[:] = copy.deepcopy(ORIGINAL_NODES)
        app.recent_packets.clear()
        self.client = app.app.test_client()

    def test_valid_packet(self):
        raw = encode(FIRE, 0, 3, 1, 45, 300, 20, 3.8)
        response = self.client.post("/api/packet", json={"hex": raw.hex()})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"ok": True, "duplicate": False})

    def test_duplicate_packet(self):
        body = {"hex": encode(FIRE, 0, 3, 1, 45, 300, 20, 3.8).hex()}
        self.client.post("/api/packet", json=body)
        response = self.client.post("/api/packet", json=body)
        self.assertEqual(response.get_json()["duplicate"], True)

    def test_bad_requests_return_400(self):
        for body in [{"hex": "0102"}, {"hex": "zz"}, {"wrong": "key"}, ["not", "a", "dict"]]:
            response = self.client.post("/api/packet", json=body)
            self.assertEqual(response.status_code, 400, body)

if __name__ == "__main__":
    unittest.main()
