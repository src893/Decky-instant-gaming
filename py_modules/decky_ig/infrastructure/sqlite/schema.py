"""Ordered schema migrations; `PRAGMA user_version` records how many ran.

Add a new script at the end to change the schema, never edit a released one.
Every script ends with the `user_version` it brings the database to.
"""

FIRST = """
DROP TABLE IF EXISTS quotes;
CREATE TABLE IF NOT EXISTS price_quotes (
    app_id INTEGER PRIMARY KEY,
    url TEXT,
    price_cents INTEGER,
    in_stock INTEGER NOT NULL,
    fetched_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS catalog (
    name_key TEXT NOT NULL,
    url TEXT NOT NULL,
    rank INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS catalog_name ON catalog (name_key, rank);
CREATE TABLE IF NOT EXISTS catalog_meta (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    refreshed_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS catalog_format (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    version INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS quote_format (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    version INTEGER NOT NULL
);
PRAGMA user_version = 1;
"""

APP_NAMES = """
CREATE TABLE IF NOT EXISTS app_names (
    app_id INTEGER PRIMARY KEY,
    name TEXT,
    fetched_at TEXT NOT NULL
);
PRAGMA user_version = 2;
"""

QUOTE_CURRENCY = """
ALTER TABLE price_quotes ADD COLUMN currency TEXT NOT NULL DEFAULT 'EUR';
PRAGMA user_version = 3;
"""

QUOTE_MARKET = """
ALTER TABLE price_quotes RENAME TO price_quotes_old;
CREATE TABLE price_quotes (
    app_id INTEGER NOT NULL,
    market TEXT NOT NULL,
    url TEXT,
    price_cents INTEGER,
    currency TEXT NOT NULL,
    in_stock INTEGER NOT NULL,
    fetched_at TEXT NOT NULL,
    PRIMARY KEY (app_id, market)
);
INSERT INTO price_quotes
    (app_id, market, url, price_cents, currency, in_stock, fetched_at)
    SELECT app_id, 'EUR', url, price_cents, currency, in_stock, fetched_at
    FROM price_quotes_old;
DROP TABLE price_quotes_old;
PRAGMA user_version = 4;
"""

MISS_RELEASE = """
CREATE TABLE IF NOT EXISTS miss_release (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    release TEXT NOT NULL
);
PRAGMA user_version = 5;
"""

MIGRATIONS = (FIRST, APP_NAMES, QUOTE_CURRENCY, QUOTE_MARKET, MISS_RELEASE)
