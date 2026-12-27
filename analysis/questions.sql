-- q1
SELECT round(sum(items_value_inr)) FROM fct_orders WHERE status='delivered'
-- q2
SELECT count(DISTINCT restaurant_id) FROM fct_clicks
-- q3
SELECT (SELECT count(*) FROM fct_clicks)*1.0/sum(impressions) AS ctr, (SELECT count(*) FROM fct_clicks)*1.0/sum(viewable_impressions) AS ctr_viewable FROM fct_impressions
-- q4
SELECT count(DISTINCT a.click_id)*1.0/(SELECT count(*) FROM fct_clicks) FROM fct_attribution a WHERE status='delivered'
-- q5
SELECT round(sum(cost_inr)), round(sum(cost_inr) FILTER (WHERE date NOT BETWEEN start_date AND end_date)) AS outside_dates FROM fct_clicks JOIN dim_campaign USING(campaign_id,restaurant_id)
-- q6
SELECT sum(items_value_inr) FILTER (WHERE lag_days<=1)/(SELECT sum(cost_inr) FROM fct_clicks) AS roas_sales_24h, sum(items_value_inr)/(SELECT sum(cost_inr) FROM fct_clicks) AS roas_7d, round(sum(items_value_inr) FILTER (WHERE lag_days<=1)) AS revenue_24h FROM fct_attribution WHERE status='delivered'
-- q7
WITH c AS (SELECT city,count(*) n FROM fct_clicks JOIN dim_restaurant USING(restaurant_id) GROUP BY 1), i AS (SELECT city,sum(impressions) m FROM fct_impressions JOIN dim_campaign USING(campaign_id) JOIN dim_restaurant USING(restaurant_id) GROUP BY 1)
SELECT city, n*1.0/m AS ctr FROM c JOIN i USING(city) ORDER BY ctr DESC LIMIT 3
-- q8
WITH c AS (SELECT cuisine,count(*) n FROM fct_clicks JOIN dim_restaurant USING(restaurant_id) GROUP BY 1), a AS (SELECT cuisine,count(DISTINCT click_id) m FROM fct_attribution JOIN dim_restaurant USING(restaurant_id) WHERE status='delivered' GROUP BY 1)
SELECT cuisine, m*1.0/n AS cvr FROM c JOIN a USING(cuisine) ORDER BY cvr DESC LIMIT 3
-- q9
SELECT restaurant_id IN (SELECT restaurant_id FROM fct_clicks) AS ran_boost, avg(items_value_inr) AS aov, count(*) n FROM fct_orders JOIN dim_restaurant USING(restaurant_id,city) WHERE status='delivered' AND date>=launch_date GROUP BY 1 ORDER BY 1
-- q10
WITH w AS (SELECT date_trunc('week',date)::DATE wk, sum(items_value_inr) gmv FROM fct_orders WHERE status='delivered' AND city='Kolkata' GROUP BY 1), x AS (SELECT *, lag(gmv) OVER(ORDER BY wk) prev, median(gmv) OVER() med FROM w)
SELECT wk, round(gmv), gmv/prev-1 AS vs_prior_week, gmv/med-1 AS vs_median, round(prev-gmv) AS fall_inr FROM x ORDER BY gmv LIMIT 1
-- q11
SELECT avg((status='cancelled')::INT), avg((status='payment_failed')::INT) FROM fct_orders
-- q12
SELECT restaurant_id, name, round(sum(cost_inr),2) spend FROM fct_clicks JOIN dim_restaurant USING(restaurant_id) GROUP BY ALL ORDER BY spend DESC LIMIT 1
-- q13
WITH s AS (SELECT restaurant_id,sum(cost_inr) v FROM fct_clicks GROUP BY 1), r AS (SELECT v,row_number() OVER(ORDER BY v DESC) i,count(*) OVER() n FROM s)
SELECT sum(v) FILTER (WHERE i<=ceil(n*0.1))/sum(v), ceil(any_value(n)*0.1) AS advertisers FROM r
-- q14
WITH w AS (SELECT week_no, sum(items_value_inr) g FROM fct_orders JOIN dim_date_city USING(date,city) WHERE status='delivered' AND week_no IN (20,21) GROUP BY 1)
SELECT max(g) FILTER (WHERE week_no=21)/max(g) FILTER (WHERE week_no=20)-1 AS change, round(max(g) FILTER (WHERE week_no=20)), round(max(g) FILTER (WHERE week_no=21)) FROM w
-- q15
SELECT count(DISTINCT customer_id) AS within_7d, (SELECT count(DISTINCT o.customer_id) FROM fct_orders o JOIN fct_clicks c ON o.customer_id=c.customer_id AND o.restaurant_id=c.restaurant_id AND o.order_ts>=c.click_ts WHERE o.status='delivered') AS any_time FROM fct_attribution WHERE status='delivered'
