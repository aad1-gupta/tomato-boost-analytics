# Data dictionary

| Table | Grain / key | Columns |
|---|---|---|
| fct_orders | order attempt / order_id | restaurant_id, customer_id (nullable), city (cleaned), order_ts, date, platform, app_version, payment_method, items_value_inr, delivery_fee_inr, discount_inr, status |
| fct_clicks | click / click_id | restaurant_id, customer_id, campaign_id, click_ts, date, cost_inr, platform |
| fct_impressions | campaign, date | impressions, viewable_impressions |
| fct_attribution | attributed order / order_id | click_id, campaign_id, restaurant_id, customer_id, items_value_inr, status, lag_days |
| fct_sessions | city, date, platform, app_version | sessions |
| dim_restaurant | restaurant_id | name, city, cuisine, rating, avg_item_price, onboarded_at, early_city, launch_date |
| dim_campaign | campaign_id | restaurant_id, start_date, end_date, cpc_bid_inr, daily_budget_inr, objective |
| dim_date_city | city, date | rain_mm, is_festival, festival_name, week_start, week_no |

## Data issues found
- 1,200 surplus order rows. One row kept per order_id, preferring a non-null customer.
- City aliases (Bangalore, Bombay, Calcutta, New Delhi) mapped to standard names.
- 397 orders lack a customer_id. They count in GMV but cannot be attributed.
- 368 clicks (Rs 3,561) fall outside their campaign dates. Kept in spend; raise with billing.
- 1,330 campaign-days were billed more than 1% over the daily budget. Raise with billing.

Relationships and keys are tested in models/tests.sql (warn_ tests report without failing).
