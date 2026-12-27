import duckdb,re,pathlib
root=pathlib.Path(__file__).parent.parent;db=duckdb.connect(str(root/'boost.duckdb'),read_only=True)
for n,q in re.findall(r'-- name: ([^\n]*)\n(.*?)(?=\n-- name|\Z)',(root/'analysis/extra_checks.sql').read_text(),re.S):
    print('\n##',n);print(db.execute(q).df().to_string(index=False))
