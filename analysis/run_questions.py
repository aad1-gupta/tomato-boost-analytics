import re,duckdb,pathlib
root=pathlib.Path(__file__).parent.parent;db=duckdb.connect(str(root/'boost.duckdb'),read_only=True)
for n,q in re.findall(r'-- (q\d+)\n(.*?)(?=\n-- q|\Z)',(root/'analysis/questions.sql').read_text(),re.S):
    print(n,db.execute(q).fetchall())
