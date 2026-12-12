import unittest

from packet import decode, encode, PACKET_SIZE, FIRE, HEARTBEAT


class TestPacket(unittest.TestCase):

    def test_encode_makes_9_bytes(self):
        raw = encode(FIRE, 0, 3, 1, 45, 300, 20, 3.8)
        self.assertEqual(len(raw), PACKET_SIZE)

    def test_round_trip(self):
        raw = encode(FIRE, 2, 3, 7, 45.5, 300, 20, 3.8, age_ms=4000)
        self.assertEqual(decode(raw), {
            "msg_type": FIRE, "hop": 2, "node_id": 3, "seq": 7,
            "temp": 45.5, "gas": 300, "humidity": 20, "battery": 3.8,
            "age_ms": 4000,
        })

    def test_wrong_length_is_rejected(self):
        with self.assertRaises(ValueError):
            decode(b"\x00" * 8)
        with self.assertRaises(ValueError):
            decode(b"\x00" * 10)

    def test_humidity_above_100_is_rejected(self):
        with self.assertRaises(ValueError):
            decode(bytes.fromhex("0000000000ff000000"))

    def test_encode_rejects_out_of_range(self):
        with self.assertRaises(ValueError):
            encode(FIRE, 0, 1024, 0, 20, 0, 50, 3.7)  # node id needs 11 bits
        with self.assertRaises(ValueError):
            encode(FIRE, 0, 1, 0, 200, 0, 50, 3.7)    # temp too high


if __name__ == "__main__":
    unittest.main()
