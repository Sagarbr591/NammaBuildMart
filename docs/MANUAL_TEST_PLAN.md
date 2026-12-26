# Manual acceptance testing — XAMPP
Use a fresh local demo database. Record pass/fail, screenshot, and error details for each step.

| ID | Scenario | Expected result |
|---|---|---|
| T01 | Import schema and run seed; check database diagnostic | All tables exist; 12 demo listings, active admin and demo accounts |
| T02 | Browse homepage / mobile browser narrow viewport | Hero, six categories, products, navigation and footer; no horizontal body overflow |
| T03 | Register a new customer; wrong and correct password | Wrong password denied; correct password redirects customer dashboard |
| T04 | Register supplier; sign in before approval | Pending status, selling blocked |
| T05 | Admin rejects pending supplier with reason; supplier signs back in | Rejection reason visible; selling unavailable |
| T06 | Admin approves supplier | Supplier can open product management |
| T07 | Supplier adds or edits material offer, price, delivery, stock, uploads JPG | Active listing appears in appropriate category |
| T08 | Upload .php or oversized non-image | Upload denied |
| T09 | Filter by brand/product/category/location/price; sort and toggle grid/list | Relevant listings displayed, correct sort |
| T10 | Compare OPC Cement 53 Grade, quantity 2 | Supplier A 2×385+40=810; Supplier B 2×400+20=820 (fresh demo) |
| T11 | Add available item to cart; exceed stock | Valid quantity accepted; excessive quantity rejected |
| T12 | Create/update/delete address; try using another account's address ID | Own addresses work; other account denied |
| T13 | Buy Now when another item is in cart | Only chosen offer in Buy Now; other cart contents retained |
| T14 | Multi-supplier checkout, home delivery / COD | Separate order per supplier. Snapshot address & totals. Stock decreases. |
| T15 | Pickup and confirmed simulated payment | Delivery charges zero; simulated_paid; no actual payment |
| T16 | Modify listing price after customer opens checkout | Old quote rejected; customer reviews current prices |
| T17 | Cancel placed order once; retry cancellation | Cancelled; stock restored once; repeat denied |
| T18 | Supplier rejects another placed order with reason | Rejected; stock restored; customer notified |
| T19 | Supplier confirms new order; customer tries cancellation | Confirm succeeds; cancellation denied |
| T20 | Advance preparing, ready dispatch, out for delivery; attempt skipping stages | Sequential states enforced; skips denied |
| T21 | Verify wrong OTP then valid OTP from owning customer's order screen | Wrong rejected; valid OTP -> OTP verified |
| T22 | Try verifying same OTP again; then mark delivered | Reuse denied; delivered allowed only after verification |
| T23 | Enter wrong OTP 5 times in another order; refresh from customer | Locked, new OTP issued, can verify new code |
| T24 | Open delivered invoice and print / save PDF | Correct item quantities, rates, fees, totals; no OTP printed |
| T25 | Submit review after delivery; repeat and try review of pending order | First eligible review accepted; other requests denied |
| T26 | Admin hides review/listing; supplier attempts to restore hidden listing | Review/rating and moderated listing hidden; supplier cannot bypass moderation |
| T27 | Suspend supplier, block customer; reactivate/unblock | Selling/access restricted; restored after admin change |
| T28 | Admin announcement; customer reads notifications | Unread count increments and clears upon marking all read |
| T29 | Use demo password reset on localhost; incorrect, valid and reused OTP | Wrong/reuse denied, valid allows new password |
| T30 | Open order URL of another customer/supplier and submit modified action POST | Authorization denied; no data changes |
| T31 | Submit missing/invalid CSRF token on POST | Action denied |
| T32 | Run estimator (5×4m, 0.36m²/tile, 10% allowance) | 62 tiles, preliminary estimate warning |
| T33 | English/Kannada toggle | Main navigation, hero and material/category names switch; remaining strings documented |
| T34 | Admin and supplier reports | Delivered orders only contribute to completed sales |
| T35 | Two independent customer sessions order remaining last unit | At most one successful purchase; no negative stock |
| T36 | Run tests/check_db.php and PHP lint all *.php files | Database diagnostic passes and no PHP syntax errors |
| T37 | Visit /app/config.php, /database/schema.sql and /uploads/ | Access denied / directory listing disabled |

Note: Do not deliberately copy secrets or personal data into screenshots. These tests require XAMPP and have not been executed in the authoring environment.
