-- Archiving replaces deleting, so teachers keep students' progress. Null means active;
-- un-archiving sets archived_at back to null and nothing else changes.
-- archived_by is the admin who archived the account, or the user themselves if they closed it.
ALTER TABLE users
    ADD COLUMN archived_at TIMESTAMPTZ,
    ADD COLUMN archived_by UUID REFERENCES users (id) ON DELETE SET NULL;

ALTER TABLE classes ADD COLUMN archived_at TIMESTAMPTZ;
