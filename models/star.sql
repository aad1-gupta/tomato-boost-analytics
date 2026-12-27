-- Star schema. Raw views raw_<name> are created by build.py.
CREATE TABLE dim_restaurant AS SELECT *, city IN ('Bengaluru','Hyderabad','Pune','Chennai') AS early_city,
  CASE WHEN city IN ('Bengaluru','Hyderabad','Pune','Chennai') THEN DATE '2026-06-01' ELSE DATE '2026-07-27' END AS launch_date
FROM raw_restaurants;
CREATE TABLE dim_campaign AS SELECT * FROM raw_campaigns;
CREATE TABLE dim_date_city AS SELECT *, date_trunc('week',date)::DATE AS week_start,
  date_diff('week',DATE '2026-04-06',date)+1 AS week_no FROM raw_calendar;
-- one row per order_id (exact duplicates removed), city aliases fixed
CREATE TABLE fct_orders AS SELECT order_id, restaurant_id, customer_id,
  CASE city WHEN 'Bangalore' THEN 'Bengaluru' WHEN 'Bombay' THEN 'Mumbai' WHEN 'Calcutta' THEN 'Kolkata'
    WHEN 'New Delhi' THEN 'Delhi' ELSE city END AS city,
  order_ts, order_ts::DATE AS date, platform, app_version, payment_method,
  items_value_inr, delivery_fee_inr, discount_inr, status
FROM (SELECT * FROM raw_orders QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY customer_id NULLS LAST)=1);
CREATE TABLE fct_clicks AS SELECT *, click_ts::DATE AS date FROM raw_ad_clicks;
CREATE TABLE fct_impressions AS SELECT * FROM raw_ad_impressions;
CREATE TABLE fct_sessions AS SELECT * FROM raw_sessions;
-- last click by the same customer on the same restaurant, at or before the order, within 7 days
CREATE TABLE fct_attribution AS
SELECT o.order_id, c.click_id, c.campaign_id, o.restaurant_id, o.customer_id, o.items_value_inr, o.status,
  date_diff('minute',c.click_ts,o.order_ts)/1440.0 AS lag_days
FROM fct_orders o ASOF JOIN fct_clicks c
  ON o.customer_id=c.customer_id AND o.restaurant_id=c.restaurant_id AND o.order_ts>=c.click_ts
WHERE o.order_ts - c.click_ts <= INTERVAL 7 DAY;
-- semantic views: one row per campaign-day / per click, so metrics never fan out
CREATE VIEW v_ads_daily AS SELECT c.campaign_id,c.restaurant_id,r.city,r.cuisine,i.date,i.impressions,i.viewable_impressions,
  coalesce(k.clicks,0) AS clicks,coalesce(k.spend,0) AS spend
FROM fct_impressions i JOIN dim_campaign c USING(campaign_id) JOIN dim_restaurant r USING(restaurant_id)
LEFT JOIN (SELECT campaign_id,date,count(*) clicks,sum(cost_inr) spend FROM fct_clicks GROUP BY 1,2) k USING(campaign_id,date);
CREATE VIEW v_click_outcome AS SELECT cl.click_id,cl.campaign_id,cl.restaurant_id,r.city,r.cuisine,cl.date,cl.cost_inr,
  (a.click_id IS NOT NULL) AS converted
FROM fct_clicks cl JOIN dim_restaurant r USING(restaurant_id)
LEFT JOIN (SELECT DISTINCT click_id FROM fct_attribution WHERE status='delivered') a USING(click_id);
