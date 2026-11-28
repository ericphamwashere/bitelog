-- BiteLog Phase 03 version of database/phase02/junction_population.sql
-- Only change: cuisines.cuisne_name -> cuisine_name (migration 001). Data is identical.

BEGIN;

INSERT INTO restaurant_cuisine (restaurant_id, cuisine_id)
SELECT r.restaurant_id, c.cuisine_id
FROM (VALUES
  ('Sonoran Sun Taqueria',        'Tempe',   'Mexican'),
  ('Saguaro Slice Pizzeria',      'Tempe',   'Pizza'),
  ('Saguaro Slice Pizzeria',      'Tempe',   'Italian'),
  ('Kiku Ramen House',            'Tempe',   'Japanese'),
  ('Bangkok Basil Kitchen',       'Tempe',   'Thai'),
  ('Masala Mesa',                 'Tempe',   'Indian'),
  ('Ember & Oak Kitchen',         'Tempe',   'American'),
  ('Desert Rose Diner',           'Phoenix', 'American'),
  ('Desert Rose Diner',           'Phoenix', 'Mexican'),
  ('Golden Lantern Dumpling Co.', 'Phoenix', 'Chinese'),
  ('Copper State Steakhouse',     'Phoenix', 'American'),
  ('Trattoria Del Valle',         'Phoenix', 'Italian'),
  ('Trattoria Del Valle',         'Phoenix', 'Pizza'),
  ('Pho Camelback',               'Phoenix', 'Vietnamese'),
  ('Lotus & Lime',                'Phoenix', 'Thai'),
  ('Lotus & Lime',                'Phoenix', 'Vietnamese'),
  ('Sakura Roll Bar',             'Phoenix', 'Japanese'),
  ('Cactus Flower Cantina',       'Phoenix', 'Mexican'),
  ('Cactus Flower Cantina',       'Phoenix', 'American'),
  ('Jade Garden Noodle Bar',      'Mesa',    'Chinese')
) AS v(restaurant_name, city, cuisine)
JOIN restaurants r ON r.name = v.restaurant_name AND r.city = v.city
JOIN cuisines    c ON c.cuisine_name = v.cuisine
ON CONFLICT DO NOTHING;

INSERT INTO saved_restaurant (user_id, restaurant_id, list_type, saved_at)
SELECT u.user_id, r.restaurant_id, v.list_type, v.saved_at
FROM (VALUES
  ('sunnydevil_alex', 'Sonoran Sun Taqueria',        'Tempe',   'favorites',   TIMESTAMP '2026-03-15 19:45:00'),
  ('sunnydevil_alex', 'Ember & Oak Kitchen',         'Tempe',   'favorites',   TIMESTAMP '2026-08-23 21:10:00'),
  ('sunnydevil_alex', 'Kiku Ramen House',            'Tempe',   'want_to_try', TIMESTAMP '2026-03-07 08:30:00'),
  ('maya.eats',       'Kiku Ramen House',            'Tempe',   'favorites',   TIMESTAMP '2026-03-06 12:32:00'),
  ('maya.eats',       'Lotus & Lime',                'Phoenix', 'favorites',   TIMESTAMP '2026-09-14 18:30:00'),
  ('maya.eats',       'Copper State Steakhouse',     'Phoenix', 'want_to_try', TIMESTAMP '2026-05-26 17:02:00'),
  ('jordan_bites',    'Sonoran Sun Taqueria',        'Tempe',   'favorites',   TIMESTAMP '2026-04-03 20:15:00'),
  ('jordan_bites',    'Bangkok Basil Kitchen',       'Tempe',   'want_to_try', TIMESTAMP '2026-04-28 13:40:00'),
  ('tempe_taco_tom',  'Sonoran Sun Taqueria',        'Tempe',   'favorites',   TIMESTAMP '2026-02-22 14:40:00'),
  ('tempe_taco_tom',  'Trattoria Del Valle',         'Phoenix', 'want_to_try', TIMESTAMP '2026-06-16 09:05:00'),
  ('priya_k',         'Bangkok Basil Kitchen',       'Tempe',   'favorites',   TIMESTAMP '2026-04-26 20:55:00'),
  ('priya_k',         'Jade Garden Noodle Bar',      'Mesa',    'want_to_try', TIMESTAMP '2026-10-02 12:15:00'),
  ('desertfoodie',    'Copper State Steakhouse',     'Phoenix', 'favorites',   TIMESTAMP '2026-05-24 23:05:00'),
  ('desertfoodie',    'Sakura Roll Bar',             'Phoenix', 'want_to_try', TIMESTAMP '2026-09-08 07:50:00'),
  ('noodle_nina',     'Pho Camelback',               'Phoenix', 'favorites',   TIMESTAMP '2026-05-17 14:00:00'),
  ('noodle_nina',     'Masala Mesa',                 'Tempe',   'want_to_try', TIMESTAMP '2026-08-10 19:22:00'),
  ('chris_dines',     'Sakura Roll Bar',             'Phoenix', 'favorites',   TIMESTAMP '2026-09-07 20:50:00'),
  ('lena_tries_it',   'Sonoran Sun Taqueria',        'Tempe',   'want_to_try', TIMESTAMP '2026-10-29 18:12:00'),
  ('lena_tries_it',   'Kiku Ramen House',            'Tempe',   'want_to_try', TIMESTAMP '2026-10-29 18:14:00'),
  ('lena_tries_it',   'Lotus & Lime',                'Phoenix', 'want_to_try', TIMESTAMP '2026-10-30 12:01:00')
) AS v(username, restaurant_name, city, list_type, saved_at)
JOIN users       u ON u.username = v.username
JOIN restaurants r ON r.name = v.restaurant_name AND r.city = v.city
ON CONFLICT DO NOTHING;

INSERT INTO follow (follower_id, following_id, followed_at)
SELECT f.user_id, t.user_id, v.followed_at
FROM (VALUES
  ('sunnydevil_alex', 'maya.eats',       TIMESTAMP '2026-01-25 10:00:00'),
  ('sunnydevil_alex', 'jordan_bites',    TIMESTAMP '2026-02-05 17:20:00'),
  ('maya.eats',       'sunnydevil_alex', TIMESTAMP '2026-01-25 13:42:00'),
  ('maya.eats',       'noodle_nina',     TIMESTAMP '2026-03-10 09:15:00'),
  ('jordan_bites',    'sunnydevil_alex', TIMESTAMP '2026-02-04 11:05:00'),
  ('jordan_bites',    'tempe_taco_tom',  TIMESTAMP '2026-02-10 20:30:00'),
  ('tempe_taco_tom',  'jordan_bites',    TIMESTAMP '2026-02-11 08:12:00'),
  ('tempe_taco_tom',  'sunnydevil_alex', TIMESTAMP '2026-03-01 16:44:00'),
  ('priya_k',         'maya.eats',       TIMESTAMP '2026-02-20 19:00:00'),
  ('priya_k',         'desertfoodie',    TIMESTAMP '2026-03-05 12:25:00'),
  ('desertfoodie',    'priya_k',         TIMESTAMP '2026-03-05 18:40:00'),
  ('desertfoodie',    'noodle_nina',     TIMESTAMP '2026-04-02 21:10:00'),
  ('noodle_nina',     'maya.eats',       TIMESTAMP '2026-03-03 07:55:00'),
  ('chris_dines',     'sunnydevil_alex', TIMESTAMP '2026-03-20 15:30:00'),
  ('chris_dines',     'desertfoodie',    TIMESTAMP '2026-05-25 10:48:00'),
  ('lena_tries_it',   'maya.eats',       TIMESTAMP '2026-10-28 20:10:00'),
  ('lena_tries_it',   'sunnydevil_alex', TIMESTAMP '2026-10-28 20:12:00'),
  ('lena_tries_it',   'priya_k',         TIMESTAMP '2026-10-29 09:03:00')
) AS v(follower_username, following_username, followed_at)
JOIN users f ON f.username = v.follower_username
JOIN users t ON t.username = v.following_username
ON CONFLICT DO NOTHING;

DO $$
DECLARE
  rc INT; sr INT; fo INT;
BEGIN
  SELECT COUNT(*) INTO rc FROM restaurant_cuisine;
  SELECT COUNT(*) INTO sr FROM saved_restaurant;
  SELECT COUNT(*) INTO fo FROM follow;
  IF rc < 20 OR sr < 20 OR fo < 18 THEN
    RAISE EXCEPTION 'Junction seed data incomplete: restaurant_cuisine=%/20, saved_restaurant=%/20, follow=%/18', rc, sr, fo;
  END IF;
  RAISE NOTICE 'BiteLog junction data OK: restaurant_cuisine=%, saved_restaurant=%, follow=%', rc, sr, fo;
END $$;

COMMIT;

SELECT 'restaurant_cuisine' AS table_name, COUNT(*) AS row_count FROM restaurant_cuisine
UNION ALL SELECT 'saved_restaurant', COUNT(*) FROM saved_restaurant
UNION ALL SELECT 'follow',           COUNT(*) FROM follow;

SELECT r.name, r.city, STRING_AGG(c.cuisine_name, ', ' ORDER BY c.cuisine_name) AS cuisines
FROM restaurants r
LEFT JOIN restaurant_cuisine rc ON rc.restaurant_id = r.restaurant_id
LEFT JOIN cuisines c            ON c.cuisine_id = rc.cuisine_id
GROUP BY r.restaurant_id, r.name, r.city
ORDER BY r.name;

SELECT u.username, r.name AS restaurant, s.list_type, s.saved_at
FROM saved_restaurant s
JOIN users u       ON u.user_id = s.user_id
JOIN restaurants r ON r.restaurant_id = s.restaurant_id
ORDER BY u.username, s.list_type, r.name;

SELECT f.username AS follower, t.username AS follows, fo.followed_at
FROM follow fo
JOIN users f ON f.user_id = fo.follower_id
JOIN users t ON t.user_id = fo.following_id
ORDER BY follower, follows;

SELECT c.cuisine_name, COUNT(rv.review_id) AS reviews, ROUND(AVG(rv.rating), 2) AS avg_rating
FROM cuisines c
JOIN restaurant_cuisine rc ON rc.cuisine_id = c.cuisine_id
JOIN reviews rv            ON rv.restaurant_id = rc.restaurant_id
GROUP BY c.cuisine_id, c.cuisine_name
ORDER BY avg_rating DESC;

SELECT COUNT(*) AS self_follows FROM follow WHERE follower_id = following_id;
