-- Failed logins per email, to limit password guessing. The key is a hash so mistyped passwords are never stored.
CREATE TABLE login_failures (
    email_hash TEXT PRIMARY KEY,
    failed_at TIMESTAMPTZ[] NOT NULL CHECK (cardinality(failed_at) BETWEEN 1 AND 5)
);
