# Decisions on the metric spec

The ads team left five things open. This is what I chose and why.

**Which revenue.** GMV is the food value (`items_value_inr`) of delivered orders only. Cancelled and payment-failed orders never earned anything, so counting them would overstate sales. I left out the delivery fee because it isn't the restaurant's money, and I did not subtract discounts, so GMV matches the "value of orders" wording in the spec.

**Which orders count.** Delivered orders for revenue. For rates like cancellations and payment failures, every order attempt is the base.

**Which impressions.** CTR uses served impressions, since the click is paid whether or not the ad was viewable. Viewable CTR is reported next to it (2.29% served, 3.52% viewable).

**Attribution window.** An order is credited to the last click by the same customer on the same restaurant, within 7 days before the order. Orders after a click are heavily bunched in the first three days and then flatten out, so 7 days catches the real effect with a little noise. Sales' 3x only reproduces with a 24-hour window (3.12x), so I report both and call 3x what it is: a count of attributed orders, not a measure of lift.

**What "week" and "active" mean.** A week runs Monday to Sunday and week 1 starts on 6 April. So week 21 is 24 to 30 August. An active campaign is one whose dates cover the day being asked about.

**Data cleaning.** One row kept per order ID. City aliases merged. Orders with no customer ID stay in GMV but cannot be attributed. Clicks outside campaign dates stay in spend and are flagged.

**Incrementality.** The four early cities against the five late cities, 6 April to 26 July, before the late cities launched. I report two views: the whole city (what the platform gets) and advertisers against later adopters (what a restaurant gets). Both are small. See FINDINGS.md for the checks and the limits.
