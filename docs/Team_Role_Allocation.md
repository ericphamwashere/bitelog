# BiteLog Phase 03: Team Role Allocation

| Team member | Role | Status | % Contribution |
|---|---|---|---|
| Eric Pham | Restaurant Search & View + PostgreSQL Integration | ✅ Completed (pull request #1) | Pending group agreement |
| Andy Le | Review Management: add, edit, and delete restaurant reviews (INSERT, UPDATE, DELETE on `reviews`) | ⏳ Assigned, implementation pending. See [Andy's guide](Andy_Review_Management_Guide.md) | Pending group agreement |
| Zoe Miller | Role not yet selected | Pending selection | Pending group agreement |
| Adam Cabezas | Role not yet selected | Pending selection | Pending group agreement |

## Available roles

Neither role is assigned until a teammate confirms it.

1. **Restaurant & Dish Management:** add, edit, and delete restaurants and dishes; manage cuisine assignments (INSERT, UPDATE, DELETE on `restaurants`, `dishes`, `restaurant_cuisine`).
2. **Saved Restaurants & User Follows:** save and unsave restaurants, follow and unfollow users (INSERT, DELETE on `saved_restaurant`, `follow`), and assist with final integration and submission.

## Notes

- Eric's completed work: restaurant list, name search, city and cuisine filters, sorting, detail page (menu, ratings, reviews), database connection layer, setup script, constraint tests, the `cuisine_name` migration (applied to Eric's local database), and automated tests. The application feature uses SELECT queries only.
- Login is optional for this project. Without it, write features can use an "Acting as" user selector read from the `users` table. The team should agree on one selector so features share it.
- Contribution percentages will be agreed together at the end, based on the work each person actually did.
