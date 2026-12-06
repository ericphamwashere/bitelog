# BiteLog Phase 03: Team Role Allocation

All four roles are confirmed.

| Team member | GitHub | Role | Status | % Contribution |
|---|---|---|---|---|
| Eric Pham | `ericphamwashere` | Restaurant Search & View, PostgreSQL Integration, Database Testing, Cuisine Column Migration | ✅ Completed (pull request #1) | Pending group agreement |
| Andy Le | `4ndyle` | Review Management: add, edit, and delete reviews (INSERT, UPDATE, DELETE on `reviews`) | ✅ Implemented and merged (pull request #4), with accounts and login. [Guide](Andy_Review_Management_Guide.md) | Pending group agreement |
| Zoe Miller | `Rainy-Skies` | Restaurant & Dish Management: add, edit, and delete restaurants and dishes; manage cuisine assignments (INSERT, UPDATE, DELETE on `restaurants`, `dishes`, `restaurant_cuisine`) | ✅ Implemented and merged ([pull request #12](https://github.com/ericphamwashere/bitelog/pull/12)); admin-only, tested against a disposable database. [Guide](Zoe_Restaurant_Dish_Management_Guide.md) | Pending group agreement |
| Adam Cabezas | `adxmcode` | Saved Restaurants & User Follows: save and unsave restaurants, follow and unfollow users (INSERT, DELETE on `saved_restaurant`, `follow`) | ✅ Implemented ([pull request #11](https://github.com/ericphamwashere/bitelog/pull/11)); integration fixes by Eric in [pull request #13](https://github.com/ericphamwashere/bitelog/pull/13). [Guide](Adam_Saved_Follows_Guide.md) | Pending group agreement |

## Feature branches

Each person creates their own branch from the latest `main`. For features still being built, use the recommended name.

| Team member | Recommended branch |
|---|---|
| Andy Le | `feature/andy-reviews` (merged) |
| Zoe Miller | `feature/zoe-restaurant-dish-management` (merged) |
| Adam Cabezas | `feature/adam-saved-follows` (commits kept unchanged; merged through pull request #13) |

## Notes

- Eric's completed work: restaurant list, name search, city and cuisine filters, sorting, detail page (menu, ratings, reviews), database connection layer, setup script, constraint tests, the `cuisine_name` migration (applied to Eric's local database), and automated tests. The application feature uses SELECT queries only.
- Pull request #4 added accounts (register, log in, log out). New features should reuse `g.user`, `login_required`, `validate_csrf`, and the `csrf_token()` template helper from `bitelog/auth.py`. Don't add a separate "Acting as" selector. The seed accounts have no documented passwords. To try write features, register a new account or use the [demo account](../README.md#demo-accounts).
- **Review follow-ups ([issue #7](https://github.com/ericphamwashere/bitelog/issues/7), closed):** Eric Pham implemented the added account and review tests, input validation, and database-outage handling in [pull request #8](https://github.com/ericphamwashere/bitelog/pull/8), with Andy's permission. Andy's commits are unchanged.
- **Final integration (Dec 6, 2026):** Zoe's work was merged unchanged. Eric added success messages and extra tests on top of it. Adam's branch removed the rating breakdown from the restaurant page, left the "Saved by" count counting list rows instead of users, broke 5 existing tests, and its Users page read columns the query didn't return. Eric fixed these in a separate branch that keeps all of Adam's commits. Each fix has a test.
- Contribution percentages will be agreed together at the end, based on the work each person actually did.
