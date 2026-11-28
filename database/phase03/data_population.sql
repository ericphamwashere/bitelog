-- BiteLog Phase 03 version of database/phase02/data_population.sql
-- Only change: cuisines.cuisne_name -> cuisine_name (migration 001). Data is identical.

BEGIN;

INSERT INTO users (username, email, password_hash, display_name, role, created_at)
VALUES
  ('bitelog_admin',   'admin@bitelog.example.com',  '$2b$12$IflxmKwx57.huREEJIX2O4A5n1WdHrwUaYdBo2n8b9C/8zF60yZb5', 'BiteLog Admin', 'admin', '2026-01-05 09:00:00'),
  ('sunnydevil_alex', 'alex.moreno@example.com',    '$2b$12$hNU/frFOT9UVjpSIo8tlEFmG6w/Qm63P8ZRakkBACk9voZ9CEF2Ba', 'Alex Moreno',   'user',  '2026-01-12 18:24:00'),
  ('maya.eats',       'maya.chen@example.com',      '$2b$12$y6FINjfcf3LbQ/qbXiH7ofJheFMWLqkANGxmwmAxvwTzYlvA8W2r9', 'Maya Chen',     'user',  '2026-01-18 12:05:00'),
  ('tempe_taco_tom',  'tom.alvarez@example.com',    '$2b$12$Xs8tL/HMjOV3KHE8gQ4U9/5SYmBYEQ3M5DSpaHPQ6hQkrZ1iO3E5h', 'Tom Alvarez',   'user',  '2026-01-20 21:47:00'),
  ('jordan_bites',    'jordan.patel@example.com',   '$2b$12$.xniJxkpMju40Lpx9uz7LVH2yd.wvR/keUqUbbl8yq73sgsQpv3ju', 'Jordan Patel',  'user',  '2026-02-03 16:30:00'),
  ('priya_k',         'priya.kapoor@example.com',   '$2b$12$nKb2WMRGDIywzUcdAhX48QO5RbWQLnm2hAffLvZkueSNkmxxyJllF', 'Priya Kapoor',  'user',  '2026-02-14 10:12:00'),
  ('desertfoodie',    'sam.rivera@example.com',     '$2b$12$/HkZiD2D5vnef.cexPHNyFZmg7Xn05MM1g3VlHOun61ElANr4drtI', 'Sam Rivera',    'user',  '2026-02-27 19:55:00'),
  ('noodle_nina',     'nina.okafor@example.com',    '$2b$12$wZUGaE.iHH7Jp/mwNQcZf7fXw1.2LUAcEdY/fSQpNgqbXy2ZvyGpZ', 'Nina Okafor',   'user',  '2026-03-02 08:41:00'),
  ('chris_dines',     'chris.walker@example.com',   '$2b$12$85wW0OLDBUcxyTsOJcRF40BZF3f6OSA5bZZziHgK6Gm7r0ZXBfHnk', 'Chris Walker',  'user',  '2026-03-19 13:18:00'),
  ('lena_tries_it',   'lena.fischer@example.com',   '$2b$12$R4.QDfks0yhZ.ybw22B.AoseD0nopfiB1G5IXcaMymYA.zD1ukXVZ', 'Lena Fischer',  'user',  '2026-10-28 20:03:00')
ON CONFLICT DO NOTHING;

INSERT INTO cuisines (cuisine_name)
VALUES
  ('Mexican'),
  ('Italian'),
  ('Pizza'),
  ('Japanese'),
  ('Thai'),
  ('American'),
  ('Chinese'),
  ('Vietnamese'),
  ('Indian')
ON CONFLICT DO NOTHING;

INSERT INTO restaurants (name, address, city, state, zip_code, phone, price_level)
SELECT v.name, v.address, v.city, v.state, v.zip_code, v.phone, v.price_level
FROM (VALUES
  ('Sonoran Sun Taqueria',        '512 S Mill Ave',           'Tempe',   'AZ', '85281', '480-555-0101', 1),
  ('Saguaro Slice Pizzeria',      '1020 E University Dr',     'Tempe',   'AZ', '85281', '480-555-0102', 1),
  ('Kiku Ramen House',            '1745 E Apache Blvd',       'Tempe',   'AZ', '85281', '480-555-0103', 2),
  ('Bangkok Basil Kitchen',       '3150 S Rural Rd',          'Tempe',   'AZ', '85282', '480-555-0104', 2),
  ('Masala Mesa',                 '930 W Broadway Rd',        'Tempe',   'AZ', '85282', '480-555-0109', 2),
  ('Ember & Oak Kitchen',         '60 E Rio Salado Pkwy',     'Tempe',   'AZ', '85281', '480-555-0114', 3),
  ('Desert Rose Diner',           '222 E Roosevelt St',       'Phoenix', 'AZ', '85004', '602-555-0105', 1),
  ('Golden Lantern Dumpling Co.', '4410 N 7th St',            'Phoenix', 'AZ', '85014', '602-555-0106', 2),
  ('Copper State Steakhouse',     '2600 E Camelback Rd',      'Phoenix', 'AZ', '85016', '602-555-0107', 4),
  ('Trattoria Del Valle',         '5120 N Central Ave',       'Phoenix', 'AZ', '85012', '602-555-0108', 3),
  ('Pho Camelback',               '3815 E Camelback Rd',      'Phoenix', 'AZ', '85018', '602-555-0110', 1),
  ('Lotus & Lime',                '118 W Washington St',      'Phoenix', 'AZ', '85003', '602-555-0111', 2),
  ('Sakura Roll Bar',             '7020 N 16th St',           'Phoenix', 'AZ', '85020', '602-555-0112', 3),
  ('Cactus Flower Cantina',       '1340 N 3rd St',            'Phoenix', 'AZ', '85004', '602-555-0113', 2),
  ('Jade Garden Noodle Bar',      '1250 S Dobson Rd',         'Mesa',    'AZ', '85202', NULL,           1)
) AS v(name, address, city, state, zip_code, phone, price_level)
WHERE NOT EXISTS (
  SELECT 1 FROM restaurants r
  WHERE r.name = v.name AND r.city = v.city
);

INSERT INTO dishes (restaurant_id, dish_name, description, price)
SELECT r.restaurant_id, v.dish_name, v.description, v.price
FROM (VALUES
  ('Sonoran Sun Taqueria',        'Tempe',   'Carne Asada Street Tacos',      'Three corn tortillas with grilled steak, onion, cilantro, and salsa verde.',        11.50),
  ('Sonoran Sun Taqueria',        'Tempe',   'Green Chile Pork Burrito',      'Slow-cooked pork in Hatch green chile with beans and rice in a flour tortilla.',   12.75),
  ('Saguaro Slice Pizzeria',      'Tempe',   'Pepperoni Slice',               'Oversized New York-style slice with cupped pepperoni.',                            4.25),
  ('Saguaro Slice Pizzeria',      'Tempe',   'Desert Heat Pie',               '16-inch pizza with jalapeno, sausage, and a hot honey drizzle.',                  18.99),
  ('Kiku Ramen House',            'Tempe',   'Tonkotsu Ramen',                'Rich pork bone broth, chashu, soft egg, scallion, and thin noodles.',             15.50),
  ('Kiku Ramen House',            'Tempe',   'Spicy Miso Ramen',              'Miso broth with chili oil, ground pork, corn, and bean sprouts.',                 15.95),
  ('Bangkok Basil Kitchen',       'Tempe',   'Pad See Ew',                    'Wide rice noodles stir-fried with egg, Chinese broccoli, and sweet soy.',         14.25),
  ('Bangkok Basil Kitchen',       'Tempe',   'Green Curry',                   'Coconut green curry with bamboo shoots, Thai basil, and choice of protein.',      15.75),
  ('Masala Mesa',                 'Tempe',   'Butter Chicken',                'Tandoori chicken simmered in a creamy tomato and butter sauce.',                  17.95),
  ('Masala Mesa',                 'Tempe',   'Garlic Naan',                   'Clay-oven flatbread brushed with garlic butter.',                                  4.50),
  ('Ember & Oak Kitchen',         'Tempe',   'Wood-Fired Smash Burger',       'Two smashed patties, American cheese, pickles, and house sauce.',                 15.00),
  ('Ember & Oak Kitchen',         'Tempe',   'Smoked Brisket Plate',          'Half pound of oak-smoked brisket with two sides.',                                22.50),
  ('Desert Rose Diner',           'Phoenix', 'Chicken Fried Steak',           'Breaded steak with country gravy, hash browns, and two eggs.',                    15.95),
  ('Desert Rose Diner',           'Phoenix', 'Huevos Rancheros',              'Fried eggs on corn tortillas with ranchero sauce, beans, and cotija.',            12.50),
  ('Golden Lantern Dumpling Co.', 'Phoenix', 'Pork Soup Dumplings',           'Eight steamed xiao long bao filled with pork and broth.',                         12.95),
  ('Golden Lantern Dumpling Co.', 'Phoenix', 'Dan Dan Noodles',               'Wheat noodles with Sichuan chili oil, ground pork, and peanuts.',                 13.50),
  ('Copper State Steakhouse',     'Phoenix', '16 oz Ribeye',                  'Bone-in ribeye grilled over mesquite, served with herb butter.',                  54.00),
  ('Copper State Steakhouse',     'Phoenix', 'Loaded Baked Potato',           'Baked potato with cheddar, bacon, sour cream, and chives.',                        9.00),
  ('Trattoria Del Valle',         'Phoenix', 'Cacio e Pepe',                  'House-made tonnarelli with pecorino and cracked black pepper.',                   21.00),
  ('Trattoria Del Valle',         'Phoenix', 'Margherita Pizza',              'Wood-fired pizza with San Marzano tomato, fresh mozzarella, and basil.',          17.50),
  ('Pho Camelback',               'Phoenix', 'Pho Tai',                       'Beef broth with rice noodles and thinly sliced rare steak.',                      13.25),
  ('Pho Camelback',               'Phoenix', 'Lemongrass Pork Banh Mi',       'Toasted baguette with grilled pork, pickled carrot, daikon, and cilantro.',       10.50),
  ('Lotus & Lime',                'Phoenix', 'Lemongrass Chicken Vermicelli', 'Rice vermicelli bowl with grilled chicken, herbs, and nuoc cham.',                14.95),
  ('Lotus & Lime',                'Phoenix', 'Mango Sticky Rice',             'Sweet coconut sticky rice with fresh mango.',                                      8.50),
  ('Sakura Roll Bar',             'Phoenix', 'Dragon Roll',                   'Shrimp tempura roll topped with avocado and eel sauce.',                          16.50),
  ('Sakura Roll Bar',             'Phoenix', 'Salmon Nigiri',                 'Two pieces of fresh salmon over seasoned rice.',                                   7.00),
  ('Cactus Flower Cantina',       'Phoenix', 'Chicken Mole Enchiladas',       'Three enchiladas with house mole poblano, crema, and sesame.',                    16.25),
  ('Cactus Flower Cantina',       'Phoenix', 'Prickly Pear Lemonade',         'Fresh lemonade sweetened with Arizona prickly pear syrup.',                        5.50),
  ('Jade Garden Noodle Bar',      'Mesa',    'Beef Chow Fun',                 'Wok-tossed wide rice noodles with beef, bean sprouts, and scallion.',             13.95),
  ('Jade Garden Noodle Bar',      'Mesa',    'Mapo Tofu',                     'Silken tofu in a spicy Sichuan bean sauce with ground pork.',                     12.50)
) AS v(restaurant_name, city, dish_name, description, price)
JOIN restaurants r ON r.name = v.restaurant_name AND r.city = v.city
WHERE NOT EXISTS (
  SELECT 1 FROM dishes d
  WHERE d.restaurant_id = r.restaurant_id AND d.dish_name = v.dish_name
);

INSERT INTO reviews (user_id, restaurant_id, rating, review_text, visit_date, created_at)
SELECT u.user_id, r.restaurant_id, v.rating, v.review_text, v.visit_date, v.created_at
FROM (VALUES

  ('sunnydevil_alex', 'Sonoran Sun Taqueria',        'Tempe',   5, 'Carne asada tacos were on point and the salsa bar has a habanero salsa that actually has some kick. Easy walk from campus.', DATE '2026-03-14', TIMESTAMP '2026-03-15 19:42:00'),
  ('sunnydevil_alex', 'Saguaro Slice Pizzeria',      'Tempe',   4, 'Great late-night slice after studying. Crust was crispy, a little greasy, but that is kind of the point.',                    DATE '2026-03-28', TIMESTAMP '2026-03-29 00:51:00'),
  ('sunnydevil_alex', 'Copper State Steakhouse',     'Phoenix', 3, 'Ribeye was cooked right but for the price I expected more. Sides were forgettable. Fine for a special occasion.',         DATE '2026-05-09', TIMESTAMP '2026-05-11 10:15:00'),
  ('sunnydevil_alex', 'Ember & Oak Kitchen',         'Tempe',   5, 'Best burger I have had in Tempe. Patio by the lake is great once it cools down in the evening.',                             DATE '2026-08-22', TIMESTAMP '2026-08-23 21:08:00'),

  ('maya.eats',       'Kiku Ramen House',            'Tempe',   5, 'The tonkotsu broth is super rich and the egg was perfectly jammy. Worth the 20 minute wait on a Friday.',                    DATE '2026-03-05', TIMESTAMP '2026-03-06 12:30:00'),
  ('maya.eats',       'Golden Lantern Dumpling Co.', 'Phoenix', 4, 'Soup dumplings were delicate and full of broth. Dan dan noodles could have been spicier.',                                   DATE '2026-04-12', TIMESTAMP '2026-04-13 09:47:00'),
  ('maya.eats',       'Sakura Roll Bar',             'Phoenix', 4, 'Fish tasted fresh and the dragon roll was pretty. A bit pricey but good for a date night.',                                  DATE '2026-06-20', TIMESTAMP '2026-06-21 22:14:00'),
  ('maya.eats',       'Pho Camelback',               'Phoenix', 3, 'Broth was decent but lacked depth compared to other places I have tried. Banh mi was the better order.',                    DATE '2026-07-02', TIMESTAMP '2026-07-03 13:02:00'),
  ('maya.eats',       'Lotus & Lime',                'Phoenix', 5, 'Vermicelli bowl was fresh and bright, and the mango sticky rice is a must. Friendly staff too.',                             DATE '2026-09-13', TIMESTAMP '2026-09-14 18:26:00'),

  ('jordan_bites',    'Sonoran Sun Taqueria',        'Tempe',   4, 'Solid tacos and fast service. Green chile burrito is huge, could easily split it.',                                          DATE '2026-04-02', TIMESTAMP '2026-04-03 20:11:00'),
  ('jordan_bites',    'Desert Rose Diner',           'Phoenix', 2, 'Waited almost 30 minutes for breakfast and the hash browns came out cold. Coffee refills were good at least.',              DATE '2026-04-19', TIMESTAMP '2026-04-20 11:40:00'),
  ('jordan_bites',    'Cactus Flower Cantina',       'Phoenix', 4, 'Mole enchiladas were really good and the prickly pear lemonade is very Arizona. Gets loud on weekends.',                  DATE '2026-06-06', TIMESTAMP '2026-06-08 09:23:00'),
  ('jordan_bites',    'Kiku Ramen House',            'Tempe',   4, 'Spicy miso hit the spot. Small dining room so expect a line around dinner time.',                                             DATE '2026-07-18', TIMESTAMP '2026-07-19 17:55:00'),

  ('tempe_taco_tom',  'Sonoran Sun Taqueria',        'Tempe',   5, 'My go-to taco spot. Tortillas taste homemade and the prices are student friendly.',                                           DATE '2026-02-21', TIMESTAMP '2026-02-22 14:37:00'),
  ('tempe_taco_tom',  'Cactus Flower Cantina',       'Phoenix', 3, 'Food was good but the portions felt small for the price. Nice atmosphere downtown.',                                          DATE '2026-05-30', TIMESTAMP '2026-06-01 08:19:00'),
  ('tempe_taco_tom',  'Masala Mesa',                 'Tempe',   4, 'Butter chicken and garlic naan were both great. Lunch buffet is a good deal.',                                               DATE '2026-08-08', TIMESTAMP '2026-08-09 15:44:00'),

  ('priya_k',         'Masala Mesa',                 'Tempe',   3, 'Decent, but the butter chicken was on the sweet side for me. Naan was fresh and the service was quick.',                   DATE '2026-03-22', TIMESTAMP '2026-03-23 19:05:00'),
  ('priya_k',         'Bangkok Basil Kitchen',       'Tempe',   5, 'Green curry was perfectly balanced and they actually make it Thai spicy if you ask. Will be back.',                         DATE '2026-04-25', TIMESTAMP '2026-04-26 20:50:00'),
  ('priya_k',         'Trattoria Del Valle',         'Phoenix', 4, 'Cacio e pepe was creamy without being heavy. Reservations recommended on weekends.',                                         DATE '2026-06-14', TIMESTAMP '2026-06-15 10:33:00'),
  ('priya_k',         'Lotus & Lime',                'Phoenix', 4, 'Good lunch spot near the office. Vermicelli bowl is light and filling.',                                                     DATE '2026-09-27', TIMESTAMP '2026-09-28 12:48:00'),

  ('desertfoodie',    'Copper State Steakhouse',     'Phoenix', 5, 'Celebrated a birthday here. Ribeye was perfect medium-rare and the service was excellent.',                                   DATE '2026-05-23', TIMESTAMP '2026-05-24 23:02:00'),
  ('desertfoodie',    'Trattoria Del Valle',         'Phoenix', 2, 'Pasta was undercooked and our server forgot the bread. Expected better at this price.',                                     DATE '2026-07-11', TIMESTAMP '2026-07-13 09:16:00'),
  ('desertfoodie',    'Desert Rose Diner',           'Phoenix', 4, 'Classic diner breakfast. The chicken fried steak is huge and the gravy is legit.',                                          DATE '2026-08-30', TIMESTAMP '2026-08-31 11:27:00'),
  ('desertfoodie',    'Ember & Oak Kitchen',         'Tempe',   4, 'Brisket was smoky and tender. Sides were average but the meat makes up for it.',                                              DATE '2026-10-04', TIMESTAMP '2026-10-05 19:39:00'),

  ('noodle_nina',     'Kiku Ramen House',            'Tempe',   3, 'Broth was good but the noodles were a little soft. Might try a different bowl next time.',                                   DATE '2026-04-08', TIMESTAMP '2026-04-09 21:12:00'),
  ('noodle_nina',     'Pho Camelback',               'Phoenix', 5, 'Really comforting pho with a clean, flavorful broth. Fast, cheap, and the staff is super nice.',                            DATE '2026-05-16', TIMESTAMP '2026-05-17 13:58:00'),
  ('noodle_nina',     'Golden Lantern Dumpling Co.', 'Phoenix', 1, 'Waited 50 minutes and half our order was wrong. Dumplings fell apart. Would not go back.',                                  DATE '2026-08-15', TIMESTAMP '2026-08-16 10:04:00'),
  ('noodle_nina',     'Bangkok Basil Kitchen',       'Tempe',   4, 'Pad see ew had great wok flavor. A little oily but I would order it again.',                                                  DATE '2026-10-11', TIMESTAMP '2026-10-12 18:21:00'),

  ('chris_dines',     'Saguaro Slice Pizzeria',      'Tempe',   2, 'Slices had been sitting under the heat lamp too long. Fine if you are desperate at 1 am.',                                  DATE '2026-06-27', TIMESTAMP '2026-06-28 02:10:00'),
  ('chris_dines',     'Sakura Roll Bar',             'Phoenix', 5, 'Best sushi I have found in Phoenix so far. Salmon nigiri melts in your mouth.',                                               DATE '2026-09-06', TIMESTAMP '2026-09-07 20:45:00')
) AS v(username, restaurant_name, city, rating, review_text, visit_date, created_at)
JOIN users       u ON u.username = v.username
JOIN restaurants r ON r.name = v.restaurant_name AND r.city = v.city
ON CONFLICT (user_id, restaurant_id) DO NOTHING;

DO $$
DECLARE
  n_users INT; n_cuisines INT; n_restaurants INT; n_dishes INT; n_reviews INT;
BEGIN
  SELECT COUNT(*) INTO n_users FROM users
   WHERE username IN ('bitelog_admin','sunnydevil_alex','maya.eats','tempe_taco_tom','jordan_bites',
                      'priya_k','desertfoodie','noodle_nina','chris_dines','lena_tries_it');
  SELECT COUNT(*) INTO n_cuisines FROM cuisines
   WHERE cuisine_name IN ('Mexican','Italian','Pizza','Japanese','Thai','American','Chinese','Vietnamese','Indian');
  SELECT COUNT(*) INTO n_restaurants FROM restaurants
   WHERE (name, city) IN (('Sonoran Sun Taqueria','Tempe'),('Saguaro Slice Pizzeria','Tempe'),('Kiku Ramen House','Tempe'),
                          ('Bangkok Basil Kitchen','Tempe'),('Masala Mesa','Tempe'),('Ember & Oak Kitchen','Tempe'),
                          ('Desert Rose Diner','Phoenix'),('Golden Lantern Dumpling Co.','Phoenix'),('Copper State Steakhouse','Phoenix'),
                          ('Trattoria Del Valle','Phoenix'),('Pho Camelback','Phoenix'),('Lotus & Lime','Phoenix'),
                          ('Sakura Roll Bar','Phoenix'),('Cactus Flower Cantina','Phoenix'),('Jade Garden Noodle Bar','Mesa'));
  SELECT COUNT(*) INTO n_dishes FROM dishes d JOIN restaurants r ON r.restaurant_id = d.restaurant_id
   WHERE r.name IN ('Sonoran Sun Taqueria','Saguaro Slice Pizzeria','Kiku Ramen House','Bangkok Basil Kitchen','Masala Mesa',
                    'Ember & Oak Kitchen','Desert Rose Diner','Golden Lantern Dumpling Co.','Copper State Steakhouse',
                    'Trattoria Del Valle','Pho Camelback','Lotus & Lime','Sakura Roll Bar','Cactus Flower Cantina','Jade Garden Noodle Bar');
  SELECT COUNT(*) INTO n_reviews FROM reviews rv JOIN users u ON u.user_id = rv.user_id
   WHERE u.username IN ('sunnydevil_alex','maya.eats','tempe_taco_tom','jordan_bites','priya_k',
                        'desertfoodie','noodle_nina','chris_dines');

  IF n_users < 10 OR n_cuisines < 9 OR n_restaurants < 15 OR n_dishes < 30 OR n_reviews < 30 THEN
    RAISE EXCEPTION 'Seed data incomplete: users=%/10 cuisines=%/9 restaurants=%/15 dishes=%/30 reviews=%/30',
                    n_users, n_cuisines, n_restaurants, n_dishes, n_reviews;
  END IF;

  RAISE NOTICE 'BiteLog seed data OK: users=%, cuisines=%, restaurants=%, dishes=%, reviews=%',
               n_users, n_cuisines, n_restaurants, n_dishes, n_reviews;
END $$;

COMMIT;
