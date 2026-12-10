import sqlite3

DATABASE = "ember.db"

def initialize_database():
    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    # Store information about each sensor node
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS nodes (
            id INTEGER PRIMARY KEY,
            x INTEGER NOT NULL,
            y INTEGER NOT NULL
        )    
    """)

    # Store sensor readings over time
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS readings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            node_id INTEGER NOT NULL,
            temperature REAL,
            humidity REAL,
            battery_voltage REAL,
            gas_index REAL,
            message_type TEXT,
            sequence INTEGER,
            hops INTEGER,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (node_id) REFERENCES nodes(id)
        )
    """)

    # Older ember.db files were made before these columns existed
    existing = [row[1] for row in cursor.execute("PRAGMA table_info(readings)")]
    for column, kind in [("gas_index", "REAL"), ("message_type", "TEXT"),
                         ("sequence", "INTEGER"), ("hops", "INTEGER")]:
        if column not in existing:
            cursor.execute(f"ALTER TABLE readings ADD COLUMN {column} {kind}")

    # Store detected fire-risk alerts
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            node_id INTEGER NOT NULL,
            risk_level TEXT NOT NULL,
            message TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            acknowledged INTEGER DEFAULT 0,
            FOREIGN KEY (node_id) REFERENCES nodes(id)
        )
    """)

    connection.commit()
    connection.close()

    print("EMBER database initialized successfully!")

def insert_initial_nodes():
    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    nodes = [
        (1, 200, 350),
        (2, 300, 250),
        (3, 200, 150),
        (4, 400, 400),
        (5, 500, 250),
        (6, 600, 150),
        (7, 650, 250),
        (8, 550, 400),
        (9, 300, 100),
        (10, 400, 180),
        (11, 700, 350),
        (12, 700, 100),
        (13, 450, 320),
        (14, 250, 450),
        (15, 750, 450)
    ]

    cursor.executemany("""
        INSERT OR IGNORE INTO nodes (id, x, y)
        values (?, ?, ?)
    """, nodes)

    connection.commit()
    connection.close()

    print("Sensor nodes inserted successfully!")


def save_reading(node_id, temperature, humidity, battery_voltage,
                 gas_index, message_type, sequence, hops):
    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    cursor.execute("""
        INSERT INTO readings (node_id, temperature, humidity, battery_voltage,
                              gas_index, message_type, sequence, hops)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (node_id, temperature, humidity, battery_voltage,
          gas_index, message_type, sequence, hops))

    connection.commit()
    connection.close()


if __name__ == "__main__":
    initialize_database()
    insert_initial_nodes()
    