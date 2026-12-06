"""Limit failed logins per email: MAX_FAILURES within WINDOW, then wait for the oldest to expire."""

from datetime import timedelta
from hashlib import sha256

MAX_FAILURES = 5
WINDOW = timedelta(minutes=15)


def email_key(email):
    """Same email, any case or spacing, gives the same key. Hashed so a mistyped password is never stored."""
    return sha256(email.strip().lower().encode()).hexdigest()


def seconds_until_allowed(connection, key):
    """Seconds until the oldest counted failure expires, or 0 if this email may try."""
    row = connection.execute(
        """SELECT CEIL(EXTRACT(EPOCH FROM min(attempt) + %s - now()))::int AS seconds
        FROM login_failures, unnest(failed_at) AS attempt
        WHERE email_hash = %s AND attempt > now() - %s
        HAVING count(*) >= %s""",
        (WINDOW, key, WINDOW, MAX_FAILURES),
    ).fetchone()
    return row["seconds"] if row else 0


def record_failure(connection, key):
    """Add a failure, keeping the newest MAX_FAILURES inside the window, and drop expired rows of other emails."""
    connection.execute(
        """INSERT INTO login_failures (email_hash, failed_at) VALUES (%s, ARRAY[now()])
        ON CONFLICT (email_hash) DO UPDATE SET failed_at = (
            SELECT (array_agg(attempt ORDER BY attempt DESC))[1:%s]
            FROM (
                SELECT attempt FROM unnest(login_failures.failed_at) AS attempt WHERE attempt > now() - %s
                UNION ALL SELECT now()
            ) AS recent (attempt)
        )""",
        (key, MAX_FAILURES, WINDOW),
    )
    connection.execute(
        """DELETE FROM login_failures
        WHERE NOT EXISTS (SELECT 1 FROM unnest(failed_at) AS attempt WHERE attempt > now() - %s)""",
        (WINDOW,),
    )


def clear_failures(connection, key):
    connection.execute("DELETE FROM login_failures WHERE email_hash = %s", (key,))
