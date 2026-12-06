--
-- PostgreSQL database dump
--


-- Dumped from database version 17.11
-- Dumped by pg_dump version 17.11

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: cuisines; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.cuisines (
    cuisine_id integer NOT NULL,
    cuisine_name character varying(50) NOT NULL
);


--
-- Name: cuisines_cuisine_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.cuisines_cuisine_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: cuisines_cuisine_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.cuisines_cuisine_id_seq OWNED BY public.cuisines.cuisine_id;


--
-- Name: dishes; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.dishes (
    dish_id integer NOT NULL,
    restaurant_id integer NOT NULL,
    dish_name character varying(100) NOT NULL,
    description text,
    price numeric(6,2),
    CONSTRAINT dishes_price_check CHECK ((price >= (0)::numeric))
);


--
-- Name: dishes_dish_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.dishes_dish_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: dishes_dish_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.dishes_dish_id_seq OWNED BY public.dishes.dish_id;


--
-- Name: follow; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.follow (
    follower_id integer NOT NULL,
    following_id integer NOT NULL,
    followed_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT chk_no_self_follow CHECK ((follower_id <> following_id))
);


--
-- Name: restaurant_cuisine; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.restaurant_cuisine (
    restaurant_id integer NOT NULL,
    cuisine_id integer NOT NULL
);


--
-- Name: restaurants; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.restaurants (
    restaurant_id integer NOT NULL,
    name character varying(100) NOT NULL,
    address character varying(150) NOT NULL,
    city character varying(50) NOT NULL,
    state character(2) NOT NULL,
    zip_code character varying(10) NOT NULL,
    phone character varying(20),
    price_level smallint,
    CONSTRAINT restaurants_price_level_check CHECK (((price_level > 0) AND (price_level < 5)))
);


--
-- Name: restaurants_restaurant_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.restaurants_restaurant_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: restaurants_restaurant_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.restaurants_restaurant_id_seq OWNED BY public.restaurants.restaurant_id;


--
-- Name: reviews; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.reviews (
    review_id integer NOT NULL,
    user_id integer NOT NULL,
    restaurant_id integer NOT NULL,
    rating smallint NOT NULL,
    review_text text,
    visit_date date,
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT reviews_rating_check CHECK (((rating > 0) AND (rating < 6)))
);


--
-- Name: reviews_review_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.reviews_review_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: reviews_review_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.reviews_review_id_seq OWNED BY public.reviews.review_id;


--
-- Name: saved_restaurant; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.saved_restaurant (
    user_id integer NOT NULL,
    restaurant_id integer NOT NULL,
    saved_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    list_type character varying(50) DEFAULT 'favorites'::character varying NOT NULL
);


--
-- Name: users; Type: TABLE; Schema: public; Owner: -
--

CREATE TABLE public.users (
    user_id integer NOT NULL,
    username character varying(30) NOT NULL,
    email character varying(100) NOT NULL,
    password_hash character varying(255) NOT NULL,
    display_name character varying(50) NOT NULL,
    role character varying(10) DEFAULT 'user'::character varying NOT NULL,
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);


--
-- Name: users_user_id_seq; Type: SEQUENCE; Schema: public; Owner: -
--

CREATE SEQUENCE public.users_user_id_seq
    AS integer
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


--
-- Name: users_user_id_seq; Type: SEQUENCE OWNED BY; Schema: public; Owner: -
--

ALTER SEQUENCE public.users_user_id_seq OWNED BY public.users.user_id;


--
-- Name: cuisines cuisine_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cuisines ALTER COLUMN cuisine_id SET DEFAULT nextval('public.cuisines_cuisine_id_seq'::regclass);


--
-- Name: dishes dish_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dishes ALTER COLUMN dish_id SET DEFAULT nextval('public.dishes_dish_id_seq'::regclass);


--
-- Name: restaurants restaurant_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.restaurants ALTER COLUMN restaurant_id SET DEFAULT nextval('public.restaurants_restaurant_id_seq'::regclass);


--
-- Name: reviews review_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviews ALTER COLUMN review_id SET DEFAULT nextval('public.reviews_review_id_seq'::regclass);


--
-- Name: users user_id; Type: DEFAULT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users ALTER COLUMN user_id SET DEFAULT nextval('public.users_user_id_seq'::regclass);


--
-- Data for Name: cuisines; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.cuisines (cuisine_id, cuisine_name) FROM stdin;
1	Mexican
2	Italian
3	Pizza
4	Japanese
5	Thai
6	American
7	Chinese
8	Vietnamese
9	Indian
\.


--
-- Data for Name: dishes; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.dishes (dish_id, restaurant_id, dish_name, description, price) FROM stdin;
1	7	Loaded Baked Potato	Baked potato with cheddar, bacon, sour cream, and chives.	9.00
2	1	Green Curry	Coconut green curry with bamboo shoots, Thai basil, and choice of protein.	15.75
3	13	Huevos Rancheros	Fried eggs on corn tortillas with ranchero sauce, beans, and cotija.	12.50
4	1	Pad See Ew	Wide rice noodles stir-fried with egg, Chinese broccoli, and sweet soy.	14.25
5	12	Spicy Miso Ramen	Miso broth with chili oil, ground pork, corn, and bean sprouts.	15.95
6	6	Lemongrass Chicken Vermicelli	Rice vermicelli bowl with grilled chicken, herbs, and nuoc cham.	14.95
7	3	Dan Dan Noodles	Wheat noodles with Sichuan chili oil, ground pork, and peanuts.	13.50
8	15	Desert Heat Pie	16-inch pizza with jalapeno, sausage, and a hot honey drizzle.	18.99
9	11	Garlic Naan	Clay-oven flatbread brushed with garlic butter.	4.50
10	6	Mango Sticky Rice	Sweet coconut sticky rice with fresh mango.	8.50
11	5	Green Chile Pork Burrito	Slow-cooked pork in Hatch green chile with beans and rice in a flour tortilla.	12.75
12	8	Margherita Pizza	Wood-fired pizza with San Marzano tomato, fresh mozzarella, and basil.	17.50
13	5	Carne Asada Street Tacos	Three corn tortillas with grilled steak, onion, cilantro, and salsa verde.	11.50
14	9	Prickly Pear Lemonade	Fresh lemonade sweetened with Arizona prickly pear syrup.	5.50
15	9	Chicken Mole Enchiladas	Three enchiladas with house mole poblano, crema, and sesame.	16.25
16	12	Tonkotsu Ramen	Rich pork bone broth, chashu, soft egg, scallion, and thin noodles.	15.50
17	4	Smoked Brisket Plate	Half pound of oak-smoked brisket with two sides.	22.50
18	2	Lemongrass Pork Banh Mi	Toasted baguette with grilled pork, pickled carrot, daikon, and cilantro.	10.50
19	3	Pork Soup Dumplings	Eight steamed xiao long bao filled with pork and broth.	12.95
20	2	Pho Tai	Beef broth with rice noodles and thinly sliced rare steak.	13.25
21	11	Butter Chicken	Tandoori chicken simmered in a creamy tomato and butter sauce.	17.95
22	7	16 oz Ribeye	Bone-in ribeye grilled over mesquite, served with herb butter.	54.00
23	13	Chicken Fried Steak	Breaded steak with country gravy, hash browns, and two eggs.	15.95
24	14	Mapo Tofu	Silken tofu in a spicy Sichuan bean sauce with ground pork.	12.50
25	8	Cacio e Pepe	House-made tonnarelli with pecorino and cracked black pepper.	21.00
26	14	Beef Chow Fun	Wok-tossed wide rice noodles with beef, bean sprouts, and scallion.	13.95
27	10	Dragon Roll	Shrimp tempura roll topped with avocado and eel sauce.	16.50
28	10	Salmon Nigiri	Two pieces of fresh salmon over seasoned rice.	7.00
29	15	Pepperoni Slice	Oversized New York-style slice with cupped pepperoni.	4.25
30	4	Wood-Fired Smash Burger	Two smashed patties, American cheese, pickles, and house sauce.	15.00
\.


--
-- Data for Name: follow; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.follow (follower_id, following_id, followed_at) FROM stdin;
10	2	2026-10-28 20:12:00
9	2	2026-03-20 15:30:00
5	2	2026-02-04 11:05:00
4	2	2026-03-01 16:44:00
3	2	2026-01-25 13:42:00
10	3	2026-10-28 20:10:00
8	3	2026-03-03 07:55:00
6	3	2026-02-20 19:00:00
2	3	2026-01-25 10:00:00
5	4	2026-02-10 20:30:00
4	5	2026-02-11 08:12:00
2	5	2026-02-05 17:20:00
10	6	2026-10-29 09:03:00
7	6	2026-03-05 18:40:00
9	7	2026-05-25 10:48:00
6	7	2026-03-05 12:25:00
7	8	2026-04-02 21:10:00
3	8	2026-03-10 09:15:00
\.


--
-- Data for Name: restaurant_cuisine; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.restaurant_cuisine (restaurant_id, cuisine_id) FROM stdin;
1	5
2	8
3	7
4	6
5	1
6	8
6	5
7	6
8	3
8	2
9	6
9	1
10	4
11	9
12	4
13	1
13	6
14	7
15	2
15	3
\.


--
-- Data for Name: restaurants; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.restaurants (restaurant_id, name, address, city, state, zip_code, phone, price_level) FROM stdin;
1	Bangkok Basil Kitchen	3150 S Rural Rd	Tempe	AZ	85282	480-555-0104	2
2	Pho Camelback	3815 E Camelback Rd	Phoenix	AZ	85018	602-555-0110	1
3	Golden Lantern Dumpling Co.	4410 N 7th St	Phoenix	AZ	85014	602-555-0106	2
4	Ember & Oak Kitchen	60 E Rio Salado Pkwy	Tempe	AZ	85281	480-555-0114	3
5	Sonoran Sun Taqueria	512 S Mill Ave	Tempe	AZ	85281	480-555-0101	1
6	Lotus & Lime	118 W Washington St	Phoenix	AZ	85003	602-555-0111	2
7	Copper State Steakhouse	2600 E Camelback Rd	Phoenix	AZ	85016	602-555-0107	4
8	Trattoria Del Valle	5120 N Central Ave	Phoenix	AZ	85012	602-555-0108	3
9	Cactus Flower Cantina	1340 N 3rd St	Phoenix	AZ	85004	602-555-0113	2
10	Sakura Roll Bar	7020 N 16th St	Phoenix	AZ	85020	602-555-0112	3
11	Masala Mesa	930 W Broadway Rd	Tempe	AZ	85282	480-555-0109	2
12	Kiku Ramen House	1745 E Apache Blvd	Tempe	AZ	85281	480-555-0103	2
13	Desert Rose Diner	222 E Roosevelt St	Phoenix	AZ	85004	602-555-0105	1
14	Jade Garden Noodle Bar	1250 S Dobson Rd	Mesa	AZ	85202	\N	1
15	Saguaro Slice Pizzeria	1020 E University Dr	Tempe	AZ	85281	480-555-0102	1
\.


--
-- Data for Name: reviews; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.reviews (review_id, user_id, restaurant_id, rating, review_text, visit_date, created_at) FROM stdin;
1	8	1	4	Pad see ew had great wok flavor. A little oily but I would order it again.	2026-10-11	2026-10-12 18:21:00
2	6	1	5	Green curry was perfectly balanced and they actually make it Thai spicy if you ask. Will be back.	2026-04-25	2026-04-26 20:50:00
3	8	2	5	Really comforting pho with a clean, flavorful broth. Fast, cheap, and the staff is super nice.	2026-05-16	2026-05-17 13:58:00
4	3	2	3	Broth was decent but lacked depth compared to other places I have tried. Banh mi was the better order.	2026-07-02	2026-07-03 13:02:00
5	8	3	1	Waited 50 minutes and half our order was wrong. Dumplings fell apart. Would not go back.	2026-08-15	2026-08-16 10:04:00
6	3	3	4	Soup dumplings were delicate and full of broth. Dan dan noodles could have been spicier.	2026-04-12	2026-04-13 09:47:00
7	7	4	4	Brisket was smoky and tender. Sides were average but the meat makes up for it.	2026-10-04	2026-10-05 19:39:00
8	2	4	5	Best burger I have had in Tempe. Patio by the lake is great once it cools down in the evening.	2026-08-22	2026-08-23 21:08:00
9	4	5	5	My go-to taco spot. Tortillas taste homemade and the prices are student friendly.	2026-02-21	2026-02-22 14:37:00
10	5	5	4	Solid tacos and fast service. Green chile burrito is huge, could easily split it.	2026-04-02	2026-04-03 20:11:00
11	2	5	5	Carne asada tacos were on point and the salsa bar has a habanero salsa that actually has some kick. Easy walk from campus.	2026-03-14	2026-03-15 19:42:00
12	6	6	4	Good lunch spot near the office. Vermicelli bowl is light and filling.	2026-09-27	2026-09-28 12:48:00
13	3	6	5	Vermicelli bowl was fresh and bright, and the mango sticky rice is a must. Friendly staff too.	2026-09-13	2026-09-14 18:26:00
14	7	7	5	Celebrated a birthday here. Ribeye was perfect medium-rare and the service was excellent.	2026-05-23	2026-05-24 23:02:00
15	2	7	3	Ribeye was cooked right but for the price I expected more. Sides were forgettable. Fine for a special occasion.	2026-05-09	2026-05-11 10:15:00
16	7	8	2	Pasta was undercooked and our server forgot the bread. Expected better at this price.	2026-07-11	2026-07-13 09:16:00
17	6	8	4	Cacio e pepe was creamy without being heavy. Reservations recommended on weekends.	2026-06-14	2026-06-15 10:33:00
18	4	9	3	Food was good but the portions felt small for the price. Nice atmosphere downtown.	2026-05-30	2026-06-01 08:19:00
19	5	9	4	Mole enchiladas were really good and the prickly pear lemonade is very Arizona. Gets loud on weekends.	2026-06-06	2026-06-08 09:23:00
20	9	10	5	Best sushi I have found in Phoenix so far. Salmon nigiri melts in your mouth.	2026-09-06	2026-09-07 20:45:00
21	3	10	4	Fish tasted fresh and the dragon roll was pretty. A bit pricey but good for a date night.	2026-06-20	2026-06-21 22:14:00
22	6	11	3	Decent, but the butter chicken was on the sweet side for me. Naan was fresh and the service was quick.	2026-03-22	2026-03-23 19:05:00
23	4	11	4	Butter chicken and garlic naan were both great. Lunch buffet is a good deal.	2026-08-08	2026-08-09 15:44:00
24	8	12	3	Broth was good but the noodles were a little soft. Might try a different bowl next time.	2026-04-08	2026-04-09 21:12:00
25	5	12	4	Spicy miso hit the spot. Small dining room so expect a line around dinner time.	2026-07-18	2026-07-19 17:55:00
26	3	12	5	The tonkotsu broth is super rich and the egg was perfectly jammy. Worth the 20 minute wait on a Friday.	2026-03-05	2026-03-06 12:30:00
27	7	13	4	Classic diner breakfast. The chicken fried steak is huge and the gravy is legit.	2026-08-30	2026-08-31 11:27:00
28	5	13	2	Waited almost 30 minutes for breakfast and the hash browns came out cold. Coffee refills were good at least.	2026-04-19	2026-04-20 11:40:00
29	9	15	2	Slices had been sitting under the heat lamp too long. Fine if you are desperate at 1 am.	2026-06-27	2026-06-28 02:10:00
30	2	15	4	Great late-night slice after studying. Crust was crispy, a little greasy, but that is kind of the point.	2026-03-28	2026-03-29 00:51:00
\.


--
-- Data for Name: saved_restaurant; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.saved_restaurant (user_id, restaurant_id, saved_at, list_type) FROM stdin;
6	1	2026-04-26 20:55:00	favorites
5	1	2026-04-28 13:40:00	want_to_try
8	2	2026-05-17 14:00:00	favorites
2	4	2026-08-23 21:10:00	favorites
10	5	2026-10-29 18:12:00	want_to_try
4	5	2026-02-22 14:40:00	favorites
5	5	2026-04-03 20:15:00	favorites
2	5	2026-03-15 19:45:00	favorites
10	6	2026-10-30 12:01:00	want_to_try
3	6	2026-09-14 18:30:00	favorites
7	7	2026-05-24 23:05:00	favorites
3	7	2026-05-26 17:02:00	want_to_try
4	8	2026-06-16 09:05:00	want_to_try
9	10	2026-09-07 20:50:00	favorites
7	10	2026-09-08 07:50:00	want_to_try
8	11	2026-08-10 19:22:00	want_to_try
10	12	2026-10-29 18:14:00	want_to_try
3	12	2026-03-06 12:32:00	favorites
2	12	2026-03-07 08:30:00	want_to_try
6	14	2026-10-02 12:15:00	want_to_try
\.


--
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: -
--

COPY public.users (user_id, username, email, password_hash, display_name, role, created_at) FROM stdin;
1	bitelog_admin	admin@bitelog.example.com	$2b$12$IflxmKwx57.huREEJIX2O4A5n1WdHrwUaYdBo2n8b9C/8zF60yZb5	BiteLog Admin	admin	2026-01-05 09:00:00
2	sunnydevil_alex	alex.moreno@example.com	$2b$12$hNU/frFOT9UVjpSIo8tlEFmG6w/Qm63P8ZRakkBACk9voZ9CEF2Ba	Alex Moreno	user	2026-01-12 18:24:00
3	maya.eats	maya.chen@example.com	$2b$12$y6FINjfcf3LbQ/qbXiH7ofJheFMWLqkANGxmwmAxvwTzYlvA8W2r9	Maya Chen	user	2026-01-18 12:05:00
4	tempe_taco_tom	tom.alvarez@example.com	$2b$12$Xs8tL/HMjOV3KHE8gQ4U9/5SYmBYEQ3M5DSpaHPQ6hQkrZ1iO3E5h	Tom Alvarez	user	2026-01-20 21:47:00
5	jordan_bites	jordan.patel@example.com	$2b$12$.xniJxkpMju40Lpx9uz7LVH2yd.wvR/keUqUbbl8yq73sgsQpv3ju	Jordan Patel	user	2026-02-03 16:30:00
6	priya_k	priya.kapoor@example.com	$2b$12$nKb2WMRGDIywzUcdAhX48QO5RbWQLnm2hAffLvZkueSNkmxxyJllF	Priya Kapoor	user	2026-02-14 10:12:00
7	desertfoodie	sam.rivera@example.com	$2b$12$/HkZiD2D5vnef.cexPHNyFZmg7Xn05MM1g3VlHOun61ElANr4drtI	Sam Rivera	user	2026-02-27 19:55:00
8	noodle_nina	nina.okafor@example.com	$2b$12$wZUGaE.iHH7Jp/mwNQcZf7fXw1.2LUAcEdY/fSQpNgqbXy2ZvyGpZ	Nina Okafor	user	2026-03-02 08:41:00
9	chris_dines	chris.walker@example.com	$2b$12$85wW0OLDBUcxyTsOJcRF40BZF3f6OSA5bZZziHgK6Gm7r0ZXBfHnk	Chris Walker	user	2026-03-19 13:18:00
10	lena_tries_it	lena.fischer@example.com	$2b$12$R4.QDfks0yhZ.ybw22B.AoseD0nopfiB1G5IXcaMymYA.zD1ukXVZ	Lena Fischer	user	2026-10-28 20:03:00
\.


--
-- Name: cuisines_cuisine_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.cuisines_cuisine_id_seq', 9, true);


--
-- Name: dishes_dish_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.dishes_dish_id_seq', 30, true);


--
-- Name: restaurants_restaurant_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.restaurants_restaurant_id_seq', 15, true);


--
-- Name: reviews_review_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.reviews_review_id_seq', 30, true);


--
-- Name: users_user_id_seq; Type: SEQUENCE SET; Schema: public; Owner: -
--

SELECT pg_catalog.setval('public.users_user_id_seq', 10, true);


--
-- Name: cuisines cuisines_cuisine_name_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cuisines
    ADD CONSTRAINT cuisines_cuisine_name_key UNIQUE (cuisine_name);


--
-- Name: cuisines cuisines_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.cuisines
    ADD CONSTRAINT cuisines_pkey PRIMARY KEY (cuisine_id);


--
-- Name: dishes dishes_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dishes
    ADD CONSTRAINT dishes_pkey PRIMARY KEY (dish_id);


--
-- Name: follow follow_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.follow
    ADD CONSTRAINT follow_pkey PRIMARY KEY (follower_id, following_id);


--
-- Name: restaurant_cuisine restaurant_cuisine_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.restaurant_cuisine
    ADD CONSTRAINT restaurant_cuisine_pkey PRIMARY KEY (restaurant_id, cuisine_id);


--
-- Name: restaurants restaurants_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.restaurants
    ADD CONSTRAINT restaurants_pkey PRIMARY KEY (restaurant_id);


--
-- Name: reviews reviews_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviews
    ADD CONSTRAINT reviews_pkey PRIMARY KEY (review_id);


--
-- Name: reviews reviews_user_id_restaurant_id_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviews
    ADD CONSTRAINT reviews_user_id_restaurant_id_key UNIQUE (user_id, restaurant_id);


--
-- Name: saved_restaurant saved_restaurant_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.saved_restaurant
    ADD CONSTRAINT saved_restaurant_pkey PRIMARY KEY (user_id, restaurant_id, list_type);


--
-- Name: users users_email_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_email_key UNIQUE (email);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (user_id);


--
-- Name: users users_username_key; Type: CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_username_key UNIQUE (username);


--
-- Name: dishes dishes_restaurant_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.dishes
    ADD CONSTRAINT dishes_restaurant_id_fkey FOREIGN KEY (restaurant_id) REFERENCES public.restaurants(restaurant_id) ON DELETE CASCADE;


--
-- Name: restaurant_cuisine fk_cuisine; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.restaurant_cuisine
    ADD CONSTRAINT fk_cuisine FOREIGN KEY (cuisine_id) REFERENCES public.cuisines(cuisine_id) ON DELETE CASCADE;


--
-- Name: follow fk_follow_follower; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.follow
    ADD CONSTRAINT fk_follow_follower FOREIGN KEY (follower_id) REFERENCES public.users(user_id) ON DELETE CASCADE;


--
-- Name: follow fk_follow_following; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.follow
    ADD CONSTRAINT fk_follow_following FOREIGN KEY (following_id) REFERENCES public.users(user_id) ON DELETE CASCADE;


--
-- Name: restaurant_cuisine fk_restaurant; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.restaurant_cuisine
    ADD CONSTRAINT fk_restaurant FOREIGN KEY (restaurant_id) REFERENCES public.restaurants(restaurant_id) ON DELETE CASCADE;


--
-- Name: saved_restaurant fk_saved_restaurant; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.saved_restaurant
    ADD CONSTRAINT fk_saved_restaurant FOREIGN KEY (restaurant_id) REFERENCES public.restaurants(restaurant_id) ON DELETE CASCADE;


--
-- Name: saved_restaurant fk_saved_user; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.saved_restaurant
    ADD CONSTRAINT fk_saved_user FOREIGN KEY (user_id) REFERENCES public.users(user_id) ON DELETE CASCADE;


--
-- Name: reviews reviews_restaurant_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviews
    ADD CONSTRAINT reviews_restaurant_id_fkey FOREIGN KEY (restaurant_id) REFERENCES public.restaurants(restaurant_id) ON DELETE CASCADE;


--
-- Name: reviews reviews_user_id_fkey; Type: FK CONSTRAINT; Schema: public; Owner: -
--

ALTER TABLE ONLY public.reviews
    ADD CONSTRAINT reviews_user_id_fkey FOREIGN KEY (user_id) REFERENCES public.users(user_id) ON DELETE CASCADE;


--
-- PostgreSQL database dump complete
--


