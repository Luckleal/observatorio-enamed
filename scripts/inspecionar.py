import sys, pathlib, openpyxl
sys.stdout.reconfigure(encoding="utf-8")
r=pathlib.Path(sys.argv[1])
for y in ("2025","2026"):
    for f in sorted((r/y/"extraido").rglob("*.txt")):
        with open(f,encoding="latin-1") as h:
            head=h.readline().strip(); ex=h.readline().strip(); n=2+sum(1 for _ in h)
        print(y,f.name,n-1,"|",head[:330],"|",ex[:160])
wb=openpyxl.load_workbook(r/"conceito/conceito_enamed_2026.xlsx",read_only=True,data_only=True)
for ws in wb:
    print("ABA",ws.title)
    for i,l in enumerate(ws.iter_rows(values_only=True)):
        if i<4: print(l)
    print("linhas",i+1)
