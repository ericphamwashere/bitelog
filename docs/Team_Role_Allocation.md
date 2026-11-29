# BiteLog Phase 03: Team Role Allocation

All four roles are confirmed.

| Team member | GitHub | Role | Status | % Contribution |
|---|---|---|---|---|
| Eric Pham | `ericphamwashere` | Restaurant Search & View, PostgreSQL Integration, Database Testing, Cuisine Column Migration | ✅ Completed (pull request #1) | Pending group agreement |
| Andy Le | `4ndyle` | Review Management: add, edit, and delete reviews (INSERT, UPDATE, DELETE on `reviews`) | ⏳ Assigned, implementation pending. [Guide](Andy_Review_Management_Guide.md) | Pending group agreement |
| Zoe Miller | `Rainy-Skies` | Restaurant & Dish Management: add, edit, and delete restaurants and dishes; manage cuisine assignments (INSERT, UPDATE, DELETE on `restaurants`, `dishes`, `restaurant_cuisine`) | ⏳ Assigned, implementation pending. [Guide](Zoe_Restaurant_Dish_Management_Guide.md) | Pending group agreement |
| Adam Cabezas | Not yet provided | Saved Restaurants & User Follows: save and unsave restaurants, follow and unfollow users (INSERT, DELETE on `saved_restaurant`, `follow`) | ⏳ Assigned, implementation pending. [Guide](Adam_Saved_Follows_Guide.md) | Pending group agreement |

## Feature branches

Each person creates their own branch from the latest `main`.

| Team member | Recommended branch |
|---|---|
| Andy Le | `feature/andy-review-management` |
| Zoe Miller | `feature/zoe-restaurant-dish-management` |
| Adam Cabezas | `feature/adam-saved-follows` |

## Notes

- Eric's completed work: restaurant list, name search, city and cuisine filters, sorting, detail page (menu, ratings, reviews), database connection layer, setup script, constraint tests, the `cuisine_name` migration (applied to Eric's local database), and automated tests. The application feature uses SELECT queries only.
- Login is optional for this project. Without it, write features can use an "Acting as" user selector read from the `users` table. Andy and Adam both need one, so they should agree on a single shared selector before building it.
- All three pending features add routes and may add links or buttons to shared pages. Keep those edits small, and merge the latest `main` before opening a pull request.
- Contribution percentages will be agreed together at the end, based on the work each person actually did.
