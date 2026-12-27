-- name: share of attributed orders from customers who had already ordered there before the click
WITH a AS (SELECT f.order_id,f.customer_id,f.restaurant_id,f.click_id FROM fct_attribution f WHERE f.status='delivered'),
c AS (SELECT a.order_id,(SELECT min(order_ts) FROM fct_orders p WHERE p.customer_id=a.customer_id AND p.restaurant_id=a.restaurant_id AND p.status='delivered') first_order,(SELECT click_ts FROM fct_clicks k WHERE k.click_id=a.click_id) clicked FROM a)
SELECT round(avg((first_order<clicked)::INT),4) AS repeat_customer_share, count(*) AS attributed_orders FROM c
-- name: click to order conversion by campaign objective
SELECT objective,count(*) AS clicks,round(avg(converted::INT),4) AS conversion_rate FROM v_click_outcome JOIN dim_campaign USING(campaign_id) GROUP BY 1 ORDER BY 1
-- name: click-through rate by CPC bid band (Rs)
SELECT round(cpc_bid_inr/2)*2 AS bid_band,count(DISTINCT campaign_id) AS campaigns,round(sum(spend)) AS spend,round(sum(clicks)*1.0/sum(impressions),4) AS ctr FROM v_ads_daily JOIN dim_campaign USING(campaign_id) GROUP BY 1 ORDER BY 1
-- name: campaign-days billed over the daily budget
SELECT count(*) AS days_over,round(sum(s-b)) AS excess_inr FROM (SELECT sum(cost_inr) s,any_value(daily_budget_inr) b FROM fct_clicks JOIN dim_campaign USING(campaign_id) GROUP BY campaign_id,date) WHERE s>b*1.01
