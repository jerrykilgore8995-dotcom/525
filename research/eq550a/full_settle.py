from full_dynamic import *
from concurrent.futures import ThreadPoolExecutor
def go():
    jobs=[(Settings(),"settled_600_1k_4",1000,4,1e-6,150),
          (Settings(),"settled_600_1k_17",1000,17,1e-6,150)]
    def run(j):
        try:return tone(*j)|{"status":"complete"}
        except Exception as e:return dict(label=j[1],status="failed",reason=str(e))
    rows=[]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for row in pool.map(run,jobs):
            rows.append(row);print(row['label'],row["status"],flush=True);(EVID/"settled.json").write_text(json.dumps(rows,indent=2)+"\n")
if __name__=="__main__":go()
