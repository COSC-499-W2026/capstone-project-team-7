ALTER TABLE sessions
    ALTER COLUMN user_id DROP NOT NULL,
    ADD COLUMN guest_id UUID UNIQUE,
    ADD CHECK (num_nonnulls(user_id, guest_id) = 1);

ALTER TABLE game_sessions
    ADD COLUMN guest_id UUID,
    ADD CHECK (guest_id IS NULL OR (student_id IS NULL AND hunt_id IS NULL));

CREATE INDEX game_sessions_guest_idx ON game_sessions (guest_id) WHERE guest_id IS NOT NULL;
