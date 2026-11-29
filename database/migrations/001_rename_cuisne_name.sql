-- BiteLog Phase 03 migration 001
-- Fixes the Phase 02 column typo: cuisines.cuisne_name -> cuisines.cuisine_name
-- (grader recommendation from Phase 02 feedback).
--
-- Safe to run more than once:
--   * renames the column only if the old spelling is still present
--   * renames the matching UNIQUE constraint so its name matches too
--   * changes no data and drops nothing
-- Roll back with 001_rename_cuisne_name_rollback.sql.
--
-- DO NOT run this on a shared database until the whole team agrees.
-- Teammates' SQL that still says "cuisne_name" will break after it runs.

BEGIN;

DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns
               WHERE table_schema = current_schema()
                 AND table_name = 'cuisines' AND column_name = 'cuisne_name') THEN
        ALTER TABLE cuisines RENAME COLUMN cuisne_name TO cuisine_name;
        RAISE NOTICE 'Renamed cuisines.cuisne_name to cuisine_name';
    ELSIF EXISTS (SELECT 1 FROM information_schema.columns
                  WHERE table_schema = current_schema()
                    AND table_name = 'cuisines' AND column_name = 'cuisine_name') THEN
        RAISE NOTICE 'cuisines.cuisine_name already exists; nothing to do';
    ELSE
        RAISE EXCEPTION 'cuisines table has neither cuisne_name nor cuisine_name';
    END IF;

    IF EXISTS (SELECT 1 FROM pg_constraint
               WHERE conrelid = 'cuisines'::regclass
                 AND conname = 'cuisines_cuisne_name_key') THEN
        ALTER TABLE cuisines RENAME CONSTRAINT cuisines_cuisne_name_key TO cuisines_cuisine_name_key;
    END IF;
END
$$;

COMMIT;
