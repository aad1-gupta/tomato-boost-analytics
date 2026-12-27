import sys,re,duckdb,pathlib
data=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else 'data');root=pathlib.Path(__file__).parent
pathlib.Path(root/'boost.duckdb').unlink(missing_ok=True)
db=duckdb.connect(str(root/'boost.duckdb'))
for n in 'orders ad_clicks ad_impressions campaigns restaurants sessions calendar'.split():
    db.execute(f"CREATE TEMP VIEW raw_{n} AS SELECT * FROM read_csv('{data/n}.csv',header=true)")
db.execute((root/'models/star.sql').read_text())
bad=0
for name,q in re.findall(r'-- name: (\w+)\n(.*)',(root/'models/tests.sql').read_text()):
    v=db.execute(q).fetchone()[0];warn=name.startswith('warn_')
    print(('WARN' if warn and v else 'FAIL' if v else 'PASS'),name,v); bad+=bool(v and not warn)
sys.exit(1 if bad else 0)
