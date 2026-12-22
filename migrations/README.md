# Migrations
`database.sql` is the source of truth and is idempotent (`CREATE TABLE IF NOT EXISTS`). For a schema change on an existing database, add a numbered script here (e.g. `002_add_column.sql`) with the `ALTER TABLE` statements, apply it in phpMyAdmin, and update `database.sql` so new installs get the same schema. `python seed.py --reset` rebuilds a development database from scratch.
