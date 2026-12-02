-- Heat Sheet Helper usage stats and error log. No swimmer names are stored.
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
  visitor TEXT,          -- random anonymous id from a first-party cookie
  type TEXT NOT NULL,    -- page_view, pdf_upload, convert_start, convert_done, highlight, download, header_edit
  path TEXT,
  status INTEGER,
  ms INTEGER,            -- how long the server took
  country TEXT,
  region TEXT,
  city TEXT,
  device TEXT,
  referrer TEXT,         -- site that linked here (host only)
  meet TEXT,             -- meet title from the program
  data TEXT              -- small JSON of counts (pages, swimmers found, selections)
);
CREATE INDEX IF NOT EXISTS idx_events_ts ON events(ts);
CREATE INDEX IF NOT EXISTS idx_events_type ON events(type);

CREATE TABLE IF NOT EXISTS errors (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
  visitor TEXT,
  source TEXT NOT NULL,  -- server, worker, browser
  path TEXT,
  status INTEGER,
  message TEXT,
  detail TEXT,
  country TEXT,
  device TEXT
);
CREATE INDEX IF NOT EXISTS idx_errors_ts ON errors(ts);
