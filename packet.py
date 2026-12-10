"""Decode (and encode, for testing) the 9-byte EMBER radio packet.

Layout comes from the Quantization Table in the hardware stack document.
Fields are packed most-significant-bit first, in this order:

    field          bits  encoding
    msg_type        2    0-3
    hop             4    hop level 0-15
    node_id        10    0-1023
    seq             8    0-255, used to spot duplicates
    temp            8    code = (T + 20) * 2      -> -20 to 107.5 C, 0.5 C steps
    gas             8    code = VOC index / 2     -> 0 to 510
    humidity        7    code = RH %              -> 0 to 100
    battery         8    code = (V - 2.8) / 0.005 -> 2.8 to 4.075 V
    age_ms         16    ms since the first trigger, 0-65535

That is 71 bits; the last bit of the 9th byte is padding.
"""

PACKET_SIZE = 9

# The table names "Heartbeat, Fire, Sync, etc." but not which number is which.
# TODO: confirm these codes with the networking/firmware team.
HEARTBEAT = 0
FIRE = 1
SYNC = 2
OTHER = 3
MSG_TYPE_NAMES = {HEARTBEAT: "heartbeat", FIRE: "fire", SYNC: "sync", OTHER: "other"}

FIELDS = [
    ("msg_type", 2),
    ("hop", 4),
    ("node_id", 10),
    ("seq", 8),
    ("temp", 8),
    ("gas", 8),
    ("humidity", 7),
    ("battery", 8),
    ("age_ms", 16),
]
TOTAL_BITS = sum(width for _, width in FIELDS)  # 71


def decode(raw):
    """Turn 9 bytes into a dict of real-world values. Raises ValueError if invalid."""
    if len(raw) != PACKET_SIZE:
        raise ValueError(f"packet must be {PACKET_SIZE} bytes, got {len(raw)}")

    bits = int.from_bytes(raw, "big")
    position = PACKET_SIZE * 8
    codes = {}
    for name, width in FIELDS:
        position -= width
        codes[name] = (bits >> position) & ((1 << width) - 1)

    if codes["humidity"] > 100:
        raise ValueError(f"humidity code {codes['humidity']} is above 100")

    return {
        "msg_type": codes["msg_type"],
        "hop": codes["hop"],
        "node_id": codes["node_id"],
        "seq": codes["seq"],
        "temp": codes["temp"] / 2 - 20,
        "gas": codes["gas"] * 2,
        "humidity": codes["humidity"],
        "battery": round(2.8 + codes["battery"] * 0.005, 3),
        "age_ms": codes["age_ms"],
    }


def encode(msg_type, hop, node_id, seq, temp, gas, humidity, battery, age_ms=0):
    """Build a 9-byte packet the same way the firmware will. Used for testing."""
    codes = {
        "msg_type": msg_type,
        "hop": hop,
        "node_id": node_id,
        "seq": seq,
        "temp": round((temp + 20) * 2),
        "gas": round(gas / 2),
        "humidity": round(humidity),
        "battery": round((battery - 2.8) / 0.005),
        "age_ms": age_ms,
    }

    bits = 0
    for name, width in FIELDS:
        value = codes[name]
        if not 0 <= value < (1 << width):
            raise ValueError(f"{name} is out of range")
        bits = (bits << width) | value

    bits <<= PACKET_SIZE * 8 - TOTAL_BITS  # padding bit at the end
    return bits.to_bytes(PACKET_SIZE, "big")
