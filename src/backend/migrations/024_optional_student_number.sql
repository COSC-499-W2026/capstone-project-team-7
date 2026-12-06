-- Student numbers are no longer collected (client privacy request), so wipe the ones already stored.
ALTER TABLE students ALTER COLUMN student_number DROP NOT NULL;
UPDATE students SET student_number = NULL;
