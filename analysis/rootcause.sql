-- name: decomposition (Kolkata, week 21 vs week 20): GMV = sessions x orders/session x AOV
WITH o AS (SELECT week_no, count(*) FILTER (WHERE status='delivered') n, sum(items_value_inr) FILTER (WHERE status='delivered') gmv, count(*) attempts FROM fct_orders JOIN dim_date_city USING(city,date) WHERE city='Kolkata' AND week_no IN (20,21) GROUP BY 1),
s AS (SELECT week_no,sum(sessions) s FROM fct_sessions JOIN dim_date_city USING(city,date) WHERE city='Kolkata' AND week_no IN (20,21) GROUP BY 1)
SELECT week_no,s AS sessions,n*1.0/s AS conversion,gmv/n AS aov,gmv,attempts*1.0/s AS attempt_rate FROM o JOIN s USING(week_no) ORDER BY 1
-- name: failing segment (25-29 Aug)
SELECT city, app_version='7.4.0' AS v740, payment_method='UPI' AS upi, count(*) attempts, avg((status='payment_failed')::INT) fail_rate FROM fct_orders WHERE date BETWEEN '2026-08-25' AND '2026-08-29' AND platform='android' AND city IN ('Kolkata','Delhi','Mumbai') GROUP BY ALL ORDER BY fail_rate DESC LIMIT 6
-- name: 7.4.0 rollout
SELECT city,min(date) first_seen,max(date) last_seen,count(*) n, avg((status='payment_failed')::INT) fail FROM fct_orders WHERE app_version='7.4.0' GROUP BY 1 ORDER BY 1
-- name: impact vs the segment's normal failure rate
WITH base AS (SELECT avg((status='payment_failed')::INT) r FROM fct_orders WHERE city='Kolkata' AND payment_method='UPI' AND date BETWEEN '2026-08-01' AND '2026-08-23'),
x AS (SELECT count(*) n, count(*) FILTER (WHERE status='payment_failed') f, avg(items_value_inr) FILTER (WHERE status='delivered') aov FROM fct_orders WHERE city='Kolkata' AND app_version='7.4.0' AND payment_method='UPI' AND date BETWEEN '2026-08-24' AND '2026-08-30')
SELECT f-n*r AS lost_orders,(f-n*r)*aov AS lost_gmv_inr FROM x,base
