CREATE TABLE IF NOT EXISTS clients (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    tag TEXT UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS timers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id INTEGER NOT NULL,
    start_timestamp REAL, -- Unix timestamp when started, NULL if stopped
    accumulated_seconds REAL DEFAULT 0,
    FOREIGN KEY(client_id) REFERENCES clients(id)
);
