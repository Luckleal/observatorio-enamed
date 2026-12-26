import sys, pathlib, openpyxl
sys.stdout.reconfigure(encoding="utf-8")
f=next(p for p in pathlib.Path(sys.argv[1]).rglob("Dicion*.xlsx") if not p.name.startswith("~$"))
for ws in openpyxl.load_workbook(f,read_only=True,data_only=True):
    print("ABA",ws.title)
    for l in ws.iter_rows(values_only=True):
        v=[str(c).replace("\n"," / ")[:220] for c in l if c is not None]
        if v: print(" | ".join(v))
