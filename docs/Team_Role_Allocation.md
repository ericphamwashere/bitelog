# BiteLog Phase 03: Proposed Role Allocation

Only Eric's row is confirmed and finished. **Every other row is a proposal** until that teammate agrees to it. We'll fill in contribution percentages together at the end, based on the work each person actually did.

| Team member | Responsibility | Difficulty | Deliverables | Depends on | Status | Est. % |
|---|---|---|---|---|---|---|
| Eric Pham | **Restaurant Search & View + PostgreSQL integration** (confirmed) | Easy–Medium | Restaurant list, name search, city/cuisine filters, detail page (menu, ratings, reviews), DB connection layer, setup script, constraint tests, `cuisine_name` migration (tested, not applied), tests, manual sections, 60–90 s video segment | Phase 02 database | ✅ Done on `feature/eric-restaurant-search` | TBD by team |
| Zoe Miller | *Proposed:* **Reviews: write, edit, delete** (INSERT/UPDATE/DELETE on `reviews`) | Medium | Add-review form on the restaurant page, edit/delete own review, error message when a constraint fails (e.g. a second review) | Eric's detail page (add a form under "Recent reviews") | ⏳ Not confirmed | TBD |
| Andy Le | *Proposed:* **Admin restaurant management** (INSERT/UPDATE/DELETE on `restaurants`, `dishes`, `restaurant_cuisine`) | Medium | Add/edit/delete restaurant and dishes, assign cuisines; shows ON DELETE CASCADE | Eric's queries for listing | ⏳ Not confirmed | TBD |
| Adam Cabezas | *Proposed:* **Saved lists + follows, final integration, report/video assembly** (INSERT/DELETE on `saved_restaurant`, `follow`) | Medium | "Save" button and My Saved page, follow/unfollow, merge branches, combined testing, assemble the final PDF (`GroupID.pdf`), edit the 10-min video, ZIP | All feature branches | ⏳ Not confirmed | TBD |

Notes:
- Login/authentication is optional for this project. If we skip it, a simple "Acting as: <user>" dropdown (read from `users`) is enough for reviews and saved lists, and the manual can say there are no login credentials.
- Every role above includes at least one write operation, so the team covers INSERT, UPDATE, and DELETE. Eric's part covers SELECT.

---

## Copy-paste version (for the group chat or a Google Doc)

```
BiteLog Phase 03: proposed roles (only Eric's is confirmed; change anything!)

Eric: Restaurant Search & View + DB connection (SELECT). DONE, on branch feature/eric-restaurant-search
Zoe (proposed): Reviews (add / edit / delete a review). INSERT + UPDATE + DELETE
Andy (proposed): Admin restaurants & dishes (add / edit / delete, assign cuisines). INSERT + UPDATE + DELETE
Adam (proposed): Saved lists + follows, merge everything, final PDF + video + ZIP

Due Dec 6. % contribution we'll decide together at the end.
```
