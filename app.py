import threading
import time

from flask import Flask, render_template, jsonify, request

from database import initialize_database, insert_initial_nodes, save_reading
from packet import decode, MSG_TYPE_NAMES, HEARTBEAT, FIRE

app = Flask(__name__)

# Make sure the database and its tables exist (safe to run every start)
initialize_database()
insert_initial_nodes()

# Sensor nodes. x/y are positions on the 800 x 500 map.
# Later steps will update this list from the radio instead of hardcoding it.
nodes = [
    {"id": 1,  "x": 200, "y": 350, "temp": 18,   "humidity": 55, "battery": 3.9},
    {"id": 2,  "x": 300, "y": 250, "temp": 19,   "humidity": 52, "battery": 3.8},
    {"id": 3,  "x": 200, "y": 150, "temp": 13,   "humidity": 65, "battery": 3.9},
    {"id": 4,  "x": 400, "y": 400, "temp": 17,   "humidity": 60, "battery": 3.4},
    {"id": 5,  "x": 500, "y": 250, "temp": 35,   "humidity": 28, "battery": 3.8},
    {"id": 6,  "x": 600, "y": 150, "temp": 58,   "humidity": 12, "battery": 3.7},
    {"id": 7,  "x": 650, "y": 250, "temp": 55,   "humidity": 15, "battery": 3.8},
    {"id": 8,  "x": 550, "y": 400, "temp": None, "humidity": None, "battery": None},
    {"id": 9,  "x": 300, "y": 100, "temp": 12,   "humidity": 68, "battery": 4.0},
    {"id": 10, "x": 400, "y": 180, "temp": 20,   "humidity": 50, "battery": 3.9},
    {"id": 11, "x": 700, "y": 350, "temp": 32,   "humidity": 25, "battery": 3.9},
    {"id": 12, "x": 700, "y": 100, "temp": 34,   "humidity": 48, "battery": 3.8},
    {"id": 13, "x": 450, "y": 320, "temp": 21,   "humidity": 62, "battery": 3.9},
    {"id": 14, "x": 250, "y": 450, "temp": 16,   "humidity": 58, "battery": 4.0},
    {"id": 15, "x": 750, "y": 450, "temp": 18,   "humidity": 35, "battery": 3.9},
]


# Retransmissions and multiple routes can deliver the same packet more than
# once. A packet with the same (node_id, seq) seen within this many seconds is
# treated as a copy. Kept short because seq is only 8 bits and wraps at 255.
DUPLICATE_WINDOW_S = 120
recent_packets = {}  # (node_id, seq) -> time first received

# The radio reader and the web server can run in different threads
state_lock = threading.Lock()


def find_or_register_node(node_id):
    """Return the node with this id, adding it if it's new.

    New nodes join without any setup on the base station (FR-12). Its position is unknown
    until it is localized, so it is not drawn on the map yet.
    """
    node = next((n for n in nodes if n["id"] == node_id), None)
    if node is None:
        node = {"id": node_id, "x": None, "y": None,
                "temp": None, "humidity": None, "battery": None, "gas": None}
        nodes.append(node)
    return node


def is_duplicate(node_id, seq, now):
    for key, first_seen in list(recent_packets.items()):
        if now - first_seen > DUPLICATE_WINDOW_S:
            del recent_packets[key]

    key = (node_id, seq)
    if key in recent_packets:
        return True
    recent_packets[key] = now
    return False


def handle_packet(raw):
    """Process one 9-byte packet received by the base station radio.

    Updates the node in memory (so the dashboard shows it within 2 s) and
    saves the reading to the database. Returns False if the packet was a
    duplicate and ignored, True otherwise. Raises ValueError if the bytes
    are not a valid packet.
    """
    packet = decode(raw)
    now = time.time()

    with state_lock:
        if is_duplicate(packet["node_id"], packet["seq"], now):
            return False

        node = find_or_register_node(packet["node_id"])
        node["last_seen"] = now
        node["hops"] = packet["hop"]

        # Only heartbeat and fire packets carry sensor readings
        if packet["msg_type"] not in (HEARTBEAT, FIRE):
            return True

        for field in ("temp", "gas", "humidity", "battery"):
            node[field] = packet[field]

        if packet["msg_type"] == FIRE:
            # When the node first triggered: used later for the fire
            # location and for working out which way it is spreading
            node["triggered_at"] = now - packet["age_ms"] / 1000

        save_reading(packet["node_id"], packet["temp"], packet["humidity"],
                     packet["battery"], packet["gas"],
                     MSG_TYPE_NAMES[packet["msg_type"]], packet["seq"],
                     packet["hop"])
    return True


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/state")
def state():
    return jsonify({"nodes": nodes})


# Lets us test without a radio: send the 9 packet bytes as a hex string.
#   curl -X POST localhost:5000/api/packet -H "Content-Type: application/json"
#        -d '{"hex": "400301829629900000"}'
# To make the hex for a packet:
#   python -c "from packet import *; print(encode(FIRE, 0, 3, 1, 45, 300, 20, 3.8).hex())"
@app.route("/api/packet", methods=["POST"])
def receive_packet():
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or not isinstance(body.get("hex"), str):
        return jsonify({"error": 'expected JSON like {"hex": "..."}'}), 400

    try:
        processed = handle_packet(bytes.fromhex(body["hex"]))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify({"ok": True, "duplicate": not processed})


# TEMPORARY (for testing step 3): visit /test/heat/3 to heat node 3 by 10 °C
@app.route("/test/heat/<int:node_id>")
def test_heat(node_id):
    for node in nodes:
        if node["id"] == node_id and node["temp"] is not None:
            node["temp"] += 10
    return f"Node {node_id} heated"


if __name__ == "__main__":
    app.run(debug=True)
