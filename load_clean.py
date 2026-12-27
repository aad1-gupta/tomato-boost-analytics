"""Rebuild boost.duckdb from the cleaned parquet files in clean/ (no raw CSVs needed)."""
import duckdb,pathlib
root=pathlib.Path(__file__).parent;p=root/'boost.duckdb';p.unlink(missing_ok=True)
db=duckdb.connect(str(p))
for f in sorted((root/'clean').glob('*.parquet')):
    db.execute(f"CREATE TABLE {f.stem} AS SELECT * FROM read_parquet('{f.as_posix()}')")
sql=(root/'models/star.sql').read_text();db.execute(sql[sql.index('-- last click by the same customer'):])
print('built',p)
