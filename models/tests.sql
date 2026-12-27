-- each query returns the number of failing rows
-- name: unique_order
SELECT count(*)-count(DISTINCT order_id) FROM fct_orders
-- name: unique_click
SELECT count(*)-count(DISTINCT click_id) FROM fct_clicks
-- name: unique_restaurant
SELECT count(*)-count(DISTINCT restaurant_id) FROM dim_restaurant
-- name: unique_campaign
SELECT count(*)-count(DISTINCT campaign_id) FROM dim_campaign
-- name: unique_impression_day
SELECT count(*)-count(DISTINCT (campaign_id,date)) FROM fct_impressions
-- name: not_null_order_keys
SELECT count(*) FROM fct_orders WHERE order_id IS NULL OR restaurant_id IS NULL OR city IS NULL OR order_ts IS NULL
-- name: rel_order_restaurant_city
SELECT count(*) FROM fct_orders o LEFT JOIN dim_restaurant r USING(restaurant_id) WHERE r.restaurant_id IS NULL OR r.city<>o.city
-- name: rel_click_campaign
SELECT count(*) FROM fct_clicks c LEFT JOIN dim_campaign k USING(campaign_id) WHERE k.campaign_id IS NULL OR k.restaurant_id<>c.restaurant_id
-- name: warn_null_customer
SELECT count(*) FROM fct_orders WHERE customer_id IS NULL
-- name: warn_click_outside_campaign_dates
SELECT count(*) FROM fct_clicks c JOIN dim_campaign k USING(campaign_id) WHERE c.date NOT BETWEEN k.start_date AND k.end_date
-- name: warn_campaign_day_over_budget
SELECT count(*) FROM (SELECT campaign_id,date FROM fct_clicks JOIN dim_campaign USING(campaign_id) GROUP BY ALL HAVING sum(cost_inr)>any_value(daily_budget_inr)*1.01)
