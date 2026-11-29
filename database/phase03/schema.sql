-- BiteLog Phase 03 version of database/phase02/schema.sql
-- Only change: cuisines.cuisne_name -> cuisine_name (migration 001). Data is identical.

CREATE TABLE users(
    user_id SERIAL PRIMARY KEY,
    username VARCHAR(30) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    display_name VARCHAR(50) NOT NULL,
    role VARCHAR(10) NOT NULL DEFAULT 'user',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE restaurants(
    restaurant_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    address VARCHAR(150) NOT NULL,
    city VARCHAR(50) NOT NULL,
    state CHAR(2) NOT NULL,
    zip_code VARCHAR(10) NOT NULL,
    phone VARCHAR(20),
    price_level SMALLINT CHECK(price_level > 0 AND price_level < 5)
);

CREATE TABLE cuisines(
    cuisine_id SERIAL PRIMARY KEY,
    cuisine_name VARCHAR(50) NOT NULL UNIQUE
);

CREATE TABLE reviews(
    review_id SERIAL PRIMARY KEY,
    user_id INT NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    restaurant_id INT NOT NULL REFERENCES restaurants(restaurant_id) ON DELETE CASCADE,
    rating SMALLINT NOT NULL CHECK(rating > 0 AND rating < 6),
    review_text TEXT,
    visit_date DATE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (user_id, restaurant_id)
);

CREATE TABLE dishes(
    dish_id SERIAL PRIMARY KEY,
    restaurant_id INT NOT NULL REFERENCES restaurants(restaurant_id) ON DELETE CASCADE,
    dish_name VARCHAR(100) NOT NULL,
    description TEXT,
    price NUMERIC(6,2) CHECK(price >= 0)
);

CREATE TABLE Restaurant_Cuisine (
    restaurant_id INT NOT NULL,
    cuisine_id INT NOT NULL,

    CONSTRAINT fk_restaurant
        FOREIGN KEY (restaurant_id)
        REFERENCES restaurants(restaurant_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_cuisine
        FOREIGN KEY (cuisine_id)
        REFERENCES cuisines(cuisine_id)
        ON DELETE CASCADE,

    PRIMARY KEY (restaurant_id, cuisine_id)
);

CREATE TABLE saved_restaurant (
    user_id INT NOT NULL,
    restaurant_id INT NOT NULL,
    saved_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    list_type VARCHAR(50) NOT NULL DEFAULT 'favorites',

    CONSTRAINT fk_saved_user
        FOREIGN KEY (user_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_saved_restaurant
        FOREIGN KEY (restaurant_id)
        REFERENCES restaurants(restaurant_id)
        ON DELETE CASCADE,

    PRIMARY KEY (user_id, restaurant_id, list_type)
);

CREATE TABLE follow (
    follower_id INT NOT NULL,
    following_id INT NOT NULL,
    followed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_follow_follower
        FOREIGN KEY (follower_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_follow_following
        FOREIGN KEY (following_id)
        REFERENCES users(user_id)
        ON DELETE CASCADE,

    CONSTRAINT chk_no_self_follow
        CHECK (follower_id <> following_id),

    PRIMARY KEY (follower_id, following_id)
);
