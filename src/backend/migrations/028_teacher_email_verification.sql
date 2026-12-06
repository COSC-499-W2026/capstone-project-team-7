-- Existing accounts keep their access. Teacher signup sets this flag for new accounts.
ALTER TABLE users ADD COLUMN teacher_email_verification_required BOOLEAN NOT NULL DEFAULT FALSE;

CREATE TABLE teacher_email_verification_tokens (
    user_id UUID PRIMARY KEY REFERENCES teachers (user_id) ON DELETE CASCADE,
    token_hash TEXT NOT NULL UNIQUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    expires_at TIMESTAMPTZ NOT NULL
);
