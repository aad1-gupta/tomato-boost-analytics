import os,re,json,time,pathlib,subprocess,sys,duckdb,requests
from fastapi import FastAPI
from fastapi.responses import FileResponse,JSONResponse
root=pathlib.Path(__file__).parent;db_path=root/'boost.duckdb'
if not db_path.exists():
    script='load_clean.py' if (root/'clean').exists() else 'build.py'
    subprocess.run([sys.executable,str(root/script)]+([] if script=='load_clean.py' else [os.environ.get('DATA_DIR','data')]),check=False)
db=duckdb.connect(str(db_path),read_only=True)   # read-only: writes fail at the database level too
metrics=(root/'semantic/metrics.yaml').read_text()
T='fct_orders fct_clicks fct_attribution fct_sessions dim_restaurant dim_campaign dim_date_city v_ads_daily v_click_outcome'.split()
SCHEMA="\n".join(f"{t}({', '.join(r[0] for r in db.execute(f'describe {t}').fetchall())})" for t in T)
SYS=f"""You write DuckDB SQL for Tomato's Boost ads team. Tables and views:
{SCHEMA}
Metric definitions:
{metrics}
Rules:
- Data covers 2026-04-06 to 2026-10-04. If no period is given, use all of it. Never ask about the period.
- CTR, clicks, impressions and ad spend by city, cuisine, restaurant, campaign or date: use v_ads_daily (CTR = sum(clicks)/sum(impressions)). Never join fct_clicks to impressions yourself.
- Conversion rate: avg(converted::int) on v_click_outcome. Attributed revenue: fct_attribution with status='delivered'.
- GMV and orders: fct_orders with status='delivered'. Rates such as cancelled or payment failed use all order attempts.
- Return ratios as fractions (0.05, not 5). "Top 10%" of N means the first ceil(0.1*N) rows.
- Week numbers: dim_date_city.week_no (week 1 starts 2026-04-06).
- Only ask a question back if the metric or subject is unclear (e.g. "is Boost good?"), as {{"clarify":"one short question"}}.
Otherwise reply JSON only: {{"sql":"one SELECT or WITH query","value_col":"column holding the headline answer (the name for 'which' questions)","chart":"bar|line|none","note":"definition used, one line"}}"""
BAD=re.compile(r'\b(insert|update|delete|drop|alter|truncate|create|replace|grant|attach|copy|pragma|install|load|export)\b',re.I)
def llm(system,user,as_json=False):
    if os.environ.get('GEMINI_API_KEY'):
        main=os.environ.get('MODEL','gemini-flash-latest');last=None
        for i,m in enumerate([main,main,'gemini-flash-lite-latest']):
            cfg={'temperature':0,'maxOutputTokens':4096}
            if as_json: cfg['responseMimeType']='application/json'
            try:
                r=requests.post(f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent',headers={'x-goog-api-key':os.environ['GEMINI_API_KEY']},
                  json={'systemInstruction':{'parts':[{'text':system}]},'contents':[{'parts':[{'text':user}]}],'generationConfig':cfg},timeout=45)
                if r.status_code in (429,500,503): last=f'{m}: HTTP {r.status_code}';time.sleep(3*(i+1));continue
                r.raise_for_status();return r.json()['candidates'][0]['content']['parts'][0]['text']
            except requests.exceptions.Timeout: last=f'{m}: timed out'
        raise RuntimeError('all model attempts failed: '+str(last))
    r=requests.post('https://api.anthropic.com/v1/messages',headers={'x-api-key':os.environ['ANTHROPIC_API_KEY'],'anthropic-version':'2023-06-01'},
      json={'model':os.environ.get('MODEL','claude-sonnet-5-6'),'max_tokens':1500,'system':system,'messages':[{'role':'user','content':user}]},timeout=60)
    r.raise_for_status();return r.json()['content'][0]['text']
def jparse(t):
    m=re.search(r'\{.*\}',t.strip(),re.S)
    if not m: raise ValueError('model did not return JSON: '+t[:200])
    return json.loads(m.group(0),strict=False)
def headline(df,col):
    if not len(df): return None
    r0=df.iloc[0]
    if col in df.columns: v=r0[col]
    else:
        text=[c for c in df.columns if df[c].dtype==object];num=[c for c in df.columns if str(df[c].dtype).startswith(('float','int'))]
        v=r0[text[0]] if text and len(df)>1 else (r0[num[0]] if num else r0.iloc[0])
    return v.item() if hasattr(v,'item') else v
app=FastAPI()
@app.post('/api/ask')
def ask(body:dict):
    q=(body.get('question') or '').strip()
    if not q: return {'answer':'Ask me a question about Boost.','value':None,'sql':''}
    if BAD.search(q): return {'answer':'I can only read data. I will not change, delete or create anything.','value':None,'sql':''}
    try: out=jparse(llm(SYS,q,True))
    except Exception as e: return JSONResponse({'answer':f'Could not reach the model: {e}','value':None,'sql':''},status_code=503)
    if out.get('clarify'): return {'answer':out['clarify'],'value':None,'sql':'','needs_clarification':True}
    sql=out.get('sql','').strip().rstrip(';')
    def safe(s): return re.match(r'(?is)^(select|with)\b',s) and ';' not in s and not BAD.search(s)
    if not safe(sql): return {'answer':'I will only run a single read-only query, and that one was not safe.','value':None,'sql':sql}
    try: df=db.execute(sql).df().head(200)
    except Exception as e:
        try:
            out=jparse(llm(SYS,f'{q}\nYour SQL failed with: {e}\nSQL: {sql}\nReturn the JSON again with fixed SQL.',True));sql=out['sql'].rstrip(';')
            if not safe(sql): raise ValueError('unsafe repair')
            df=db.execute(sql).df().head(200)
        except Exception as e2: return {'answer':f'The query failed: {e2}','value':None,'sql':sql}
    value=headline(df,out.get('value_col'))
    try: ans=llm('Answer in 1-3 plain sentences using only this result. Name the definition used. Indian formatting for rupees.',f'Question: {q}\nDefinition note: {out.get("note","")}\nResult:\n{df.head(15).to_string(index=False)}')
    except Exception: ans=f'Result: {value}. ({out.get("note","")})'
    return {'answer':ans,'value':value,'sql':sql,'chart':out.get('chart','none'),'columns':list(df.columns),'rows':json.loads(df.head(50).to_json(orient='values')),'note':out.get('note')}
def rows(q,*a): return db.execute(q,list(a)).df().to_dict('records')
@app.get('/api/dash/ads')
def dash_ads(city:str|None=None,start:str='2026-04-06',end:str='2026-10-04'):
    c=city or None
    f="(?::VARCHAR IS NULL OR {0}=?) AND {1} BETWEEN ?::DATE AND ?::DATE"
    p=[c,c,start,end]
    weekly=rows("SELECT d.week_no,r.early_city,sum(o.items_value_inr) gmv FROM fct_orders o JOIN dim_restaurant r USING(restaurant_id,city) JOIN dim_date_city d USING(city,date) WHERE o.status='delivered' AND "+f.format('city','date')+" GROUP BY 1,2 ORDER BY 1,2",*p)
    cities=rows("SELECT city,sum(clicks)*1.0/sum(impressions) ctr,sum(spend) spend FROM v_ads_daily WHERE "+f.format('city','date')+" GROUP BY city ORDER BY ctr DESC",*p)
    k=rows("SELECT coalesce(sum(spend),0) spend,coalesce(sum(clicks),0) clicks,sum(clicks)*1.0/sum(impressions) ctr FROM v_ads_daily WHERE "+f.format('city','date'),*p)[0]
    k['conversion']=rows("SELECT avg(converted::INT) v FROM v_click_outcome WHERE "+f.format('city','date'),*p)[0]['v']
    rev=rows("SELECT coalesce(sum(a.items_value_inr),0) v FROM fct_attribution a JOIN fct_clicks x ON x.click_id=a.click_id JOIN dim_restaurant r ON r.restaurant_id=a.restaurant_id WHERE a.status='delivered' AND "+f.format('r.city','x.date'),*p)[0]['v']
    k['attributed_roas_7d']=rev/k['spend'] if k['spend'] else None
    return {'weekly':weekly,'city':cities,'kpi':k,
     'headline':{'naive_roas_24h':3.12,'naive_roas_7d':3.79,'incremental_roas_advertiser':0.54,'ci':[0.29,0.78],'incremental_roas_city':0.46,'ci_city':[-0.15,1.05]}}
@app.get('/api/dash/restaurant/{rid}')
def dash_rest(rid:str):
    return {'daily':rows("SELECT date,count(*) clicks,sum(cost_inr) spend FROM fct_clicks WHERE restaurant_id=? GROUP BY 1 ORDER BY 1",rid),
     'summary':rows("SELECT count(*) clicks,coalesce(sum(cost_inr),0) spend FROM fct_clicks WHERE restaurant_id=?",rid)+rows("SELECT count(*) attributed_orders,coalesce(sum(items_value_inr),0) attributed_gmv FROM fct_attribution WHERE restaurant_id=? AND status='delivered'",rid),
     'note':'Attributed orders include customers who would have ordered anyway. Across Boost, about 1 in 7 attributed rupees was new.'}
@app.get('/')
def home(): return FileResponse(root/'static/index.html')
