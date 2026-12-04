-- A clue with a class is only for that class's hunts; no class means the shared pool every game uses.
-- CASCADE removes the clue with its class. SET NULL would quietly make it public.
ALTER TABLE location_clues ADD COLUMN class_id UUID REFERENCES classes (id) ON DELETE CASCADE;

-- The class a hunt game belongs to, kept like hunt_building so skipping still works if the teacher deletes the hunt.
ALTER TABLE game_sessions ADD COLUMN hunt_class_id UUID REFERENCES classes (id) ON DELETE SET NULL;
