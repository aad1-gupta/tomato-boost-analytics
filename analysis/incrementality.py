"""Staggered-rollout DiD. Window 6 Apr-26 Jul: 8 weeks pre, 8 weeks post; late cities are untreated throughout."""
import duckdb,pathlib,itertools,numpy as np,pandas as pd,statsmodels.formula.api as smf
root=pathlib.Path(__file__).parent.parent;db=duckdb.connect(str(root/'boost.duckdb'),read_only=True)
p=db.sql("""SELECT city,date_trunc('week',date)::DATE wk,count(*) orders,sum(items_value_inr) gmv FROM fct_orders
 WHERE status='delivered' AND date<'2026-07-27' GROUP BY 1,2 ORDER BY 1,2""").df()
early=['Bengaluru','Chennai','Hyderabad','Pune'];start=pd.Timestamp('2026-06-01')
p['wk']=pd.to_datetime(p.wk)
spend=db.execute("SELECT sum(cost_inr) FROM fct_clicks JOIN dim_restaurant USING(restaurant_id) WHERE early_city AND date<'2026-07-27'").fetchone()[0]
pre=p[p.wk<start];post=p[p.wk>=start]
def did(y,treated):
    m=p.assign(y=y,t=p.city.isin(treated),post=p.wk>=start).groupby(['t','post']).y.mean()
    return (m[True,True]-m[True,False])-(m[False,True]-m[False,False])
rng=np.random.default_rng(1);cities=sorted(p.city.unique())
for col in ['orders','gmv']:
    y=np.log(p[col]);b=did(y,early)
    # randomisation inference over all 126 choices of 4 cities
    null=np.array([did(y,list(s)) for s in itertools.combinations(cities,4)])
    # 95% CI: resample whole cities within each group
    ch=y.groupby([p.city,p.wk>=start]).mean().unstack();d=ch[True]-ch[False]
    a=d[d.index.isin(early)].values;c=d[~d.index.isin(early)].values
    boot=[rng.choice(a,4).mean()-rng.choice(c,5).mean() for _ in range(20000)]
    lo,hi=np.percentile(boot,[2.5,97.5])
    base=post[post.city.isin(early)][col].sum()
    inc=lambda e:base*(1-np.exp(-e))
    print(col,f"effect {np.expm1(b):+.2%} CI [{np.expm1(lo):+.2%},{np.expm1(hi):+.2%}] RI p={np.mean(np.abs(null)>=abs(b)-1e-12):.3f}")
    print(f"  incremental {col} {inc(b):,.0f} [{inc(lo):,.0f}, {inc(hi):,.0f}] spend {spend:,.0f}")
    if col=='gmv': print(f"  incremental ROAS {inc(b)/spend:.2f} [{inc(lo)/spend:.2f}, {inc(hi)/spend:.2f}]")
# parallel trends: pre-period slope difference and event study
q=pre.assign(y=np.log(pre.orders),t=pre.city.isin(early).astype(int),w=(pre.wk-pre.wk.min()).dt.days//7)
m=smf.ols('y~C(city)+C(w)+t:w',q).fit(cov_type='cluster',cov_kwds={'groups':q.city.astype('category').cat.codes})
print('pre-trend slope diff per week',m.params['t:w'],m.conf_int().loc['t:w'].tolist(),m.pvalues['t:w'])
p['g']=np.where(p.city.isin(early),'early','late');e=np.log(p.orders).groupby([p.g,p.wk]).mean().unstack(0)
diff=e.early-e.late;diff-=diff[diff.index<start].mean();print('event study (gap vs pre mean)');print(diff.round(4).to_string())
# naive, same window and cities
n=db.execute("""SELECT count(*),sum(a.items_value_inr) FROM fct_attribution a JOIN fct_orders o USING(order_id) JOIN dim_restaurant r ON r.restaurant_id=a.restaurant_id
 WHERE a.status='delivered' AND early_city AND o.date BETWEEN '2026-06-01' AND '2026-07-26'""").fetchone()
print('naive orders',n[0],'naive ROAS',n[1]/spend)
# restaurant level: early adopters vs restaurants that adopted later (after 27 Jul), same pre/post
x=db.execute("""WITH a AS (SELECT restaurant_id,min(start_date) s,any_value(end_date) e FROM dim_campaign GROUP BY 1),
 w AS (SELECT restaurant_id,date>='2026-06-01' post,count(*)/8.0 n FROM fct_orders WHERE status='delivered' AND date<'2026-07-27' GROUP BY ALL)
 SELECT restaurant_id,city,early_city,s IS NOT NULL adopter,post,n FROM w JOIN dim_restaurant USING(restaurant_id) LEFT JOIN a USING(restaurant_id)""").df()
z=x.pivot_table(index=['restaurant_id','city','early_city','adopter'],columns='post',values='n').fillna(0).reset_index()
z['d']=np.log1p(z[True])-np.log1p(z[False])
g=z.groupby(['early_city','adopter']).d.agg(['mean','count','sem']);print(g)
for label,ca,cb in [('adopter effect (early vs later-adopting)',(True,True),(False,True)),('non-adopter spillover',(True,False),(False,False))]:
    e_=g.loc[ca,'mean']-g.loc[cb,'mean'];se=np.hypot(g.loc[ca,'sem'],g.loc[cb,'sem']);print(label,f"{np.expm1(e_):+.2%} [{np.expm1(e_-1.96*se):+.2%},{np.expm1(e_+1.96*se):+.2%}]")
# robustness 1: city-week TWFE with rain and festival controls
r=db.execute("""SELECT o.city,week_start wk,count(*) orders,avg(rain_mm) rain,count(DISTINCT CASE WHEN is_festival THEN o.date END) fest
 FROM fct_orders o JOIN dim_date_city d USING(city,date) WHERE status='delivered' AND o.date<'2026-07-27' GROUP BY 1,2""").df()
r['treat']=(r.city.isin(early)&(pd.to_datetime(r.wk)>=start)).astype(int)
f=smf.ols('np.log(orders)~treat+rain+fest+C(city)+C(wk)',r).fit();print('with weather/festival controls',np.expm1(f.params.treat))
# robustness 2: drop the 3-week adoption ramp
q=p[(p.wk<start)|(p.wk>=pd.Timestamp('2026-06-22'))].copy();q['treat']=(q.city.isin(early)&(q.wk>=start)).astype(int)
print('after ramp only',np.expm1(smf.ols('np.log(orders)~treat+C(city)+C(wk)',q).fit().params.treat))
# robustness 3: placebo launch on 4 May, pre-period only
q=pre.copy();q['treat']=(q.city.isin(early)&(q.wk>=pd.Timestamp('2026-05-04'))).astype(int)
print('placebo',np.expm1(smf.ols('np.log(orders)~treat+C(city)+C(wk)',q).fit().params.treat))
# adopter-level incremental orders and ROAS (what an advertiser got)
base_n,base_g=db.execute("""SELECT count(*),sum(items_value_inr) FROM fct_orders JOIN dim_restaurant USING(restaurant_id,city) WHERE early_city AND status='delivered'
 AND date>='2026-06-01' AND date<'2026-07-27' AND restaurant_id IN (SELECT restaurant_id FROM dim_campaign)""").fetchone()
e_=g.loc[(True,True),'mean']-g.loc[(False,True),'mean'];se=np.hypot(g.loc[(True,True),'sem'],g.loc[(False,True),'sem'])
for lab,v in [('point',e_),('lo',e_-1.96*se),('hi',e_+1.96*se)]:
    s_=1-np.exp(-v);print('advertiser',lab,'inc orders',round(base_n*s_),'iROAS',round(base_g*s_/spend,2))
