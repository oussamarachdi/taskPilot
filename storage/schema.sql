CREATE TABLE IF NOT EXISTS tasks (
id TEXT PRIMARY KEY,
title TEXT NOT NULL,
notes TEXT,
due TEXT, 
status TEXT NOT NULL DEFAULT 'open', 
tags TEXT, 
created_at TEXT NOT NULL
);


CREATE INDEX IF NOT EXISTS idx_tasks_status ON tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_due ON tasks(due);