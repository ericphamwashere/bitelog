-- Rollback for migration 001: cuisines.cuisine_name -> cuisines.cuisne_name
-- Restores the original Phase 02 spelling. Safe to run more than once.

BEGIN;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns
               WHERE table_schema = current_schema()
                 AND table_name = 'cuisines' AND column_name = 'cuisine_name') THEN
        ALTER TABLE cuisines RENAME COLUMN cuisine_name TO cuisne_name;
        RAISE NOTICE 'Renamed cuisines.cuisine_name back to cuisne_name';
    ELSE
        RAISE NOTICE 'cuisines.cuisne_name already present; nothing to do';
    END IF;

    IF EXISTS (SELECT 1 FROM pg_constraint
               WHERE conrelid = 'cuisines'::regclass
                 AND conname = 'cuisines_cuisine_name_key') THEN
        ALTER TABLE cuisines RENAME CONSTRAINT cuisines_cuisine_name_key TO cuisines_cuisne_name_key;
    END IF;
END
$$;

COMMIT;
