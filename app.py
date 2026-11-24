from flask import Flask, render_template, jsonify

app = Flask(__name__)

# Sensor nodes. x/y are positions on the 800 x 500 map.
# Later steps will update this list from the radio instead of hardcoding it.
nodes = [
    {"id": 1,  "x": 200, "y": 350, "status": "normal",  "temp": 18,   "battery": 3.9},
    {"id": 2,  "x": 300, "y": 250, "status": "normal",  "temp": 19,   "battery": 3.8},
    {"id": 3,  "x": 200, "y": 150, "status": "cool",    "temp": 13,   "battery": 3.9},
    {"id": 4,  "x": 400, "y": 400, "status": "normal",  "temp": 17,   "battery": 3.4},
    {"id": 5,  "x": 500, "y": 250, "status": "warm",    "temp": 35,   "battery": 3.8},
    {"id": 6,  "x": 600, "y": 150, "status": "hot",     "temp": 58,   "battery": 3.7},
    {"id": 7,  "x": 650, "y": 250, "status": "hot",     "temp": 55,   "battery": 3.8},
    {"id": 8,  "x": 550, "y": 400, "status": "offline", "temp": None, "battery": None},
    {"id": 9,  "x": 300, "y": 100, "status": "cool",    "temp": 12,   "battery": 4.0},
    {"id": 10, "x": 400, "y": 180, "status": "normal",  "temp": 20,   "battery": 3.9},
    {"id": 11, "x": 700, "y": 350, "status": "warm",    "temp": 32,   "battery": 3.9},
    {"id": 12, "x": 700, "y": 100, "status": "warm",    "temp": 34,   "battery": 3.8},
    {"id": 13, "x": 450, "y": 320, "status": "normal",  "temp": 21,   "battery": 3.9},
    {"id": 14, "x": 250, "y": 450, "status": "normal",  "temp": 16,   "battery": 4.0},
    {"id": 15, "x": 750, "y": 450, "status": "normal",  "temp": 18,   "battery": 3.9},
]


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/state")
def state():
    return jsonify({"nodes": nodes})


if __name__ == "__main__":
    app.run(debug=True)
