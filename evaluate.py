"""Benchmark demo or configured live provider against synthetic gold answers."""
import argparse, json, tempfile, os
from pathlib import Path
from app.documents import extract
from app.storage import db, accessible_chunks
from app.retrieval import retrieve, answer

def run():
    root=Path(__file__).resolve().parent
    items=json.loads((root/"demo/evaluation.json").read_text())
    with tempfile.TemporaryDirectory() as d:
        os.environ["RAG_DB"]=str(Path(d)/"eval.db")
        with db() as c:
            u=c.execute("INSERT INTO users(username,password) VALUES('eval','not-used')").lastrowid
            doc=c.execute("INSERT INTO docs(owner,name,visibility) VALUES(?,?,?)",(u,"handbook.txt","private")).lastrowid
            c.executemany("INSERT INTO chunks(doc_id,location,content) VALUES(?,?,?)",[(doc,loc,text) for loc,text in extract("handbook.txt",(root/"demo/handbook.txt").read_bytes())])
            chunks=accessible_chunks(c,u)
            results=[]
            for item in items:
                r=answer(item["question"],retrieve(c,item["question"],chunks))
                expected=item["expected"]
                ok=(not r["grounded"]) if expected is None else (expected.casefold() in r["answer"].casefold() and bool(r["citations"]))
                results.append({"question":item["question"],"expected":expected,"pass":ok,"answer":r["answer"]})
    passed=sum(r["pass"] for r in results)
    return {"passed":passed,"total":len(results),"accuracy":round(passed/len(results),3),"results":results}

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--output");args=parser.parse_args()
    report=run()
    print(f"{report['passed']}/{report['total']} passed ({report['accuracy']:.1%})")
    for r in report["results"]:
        if not r["pass"]: print("FAIL:",r["question"],"->",r["answer"][:150])
    if args.output: Path(args.output).write_text(json.dumps(report,ensure_ascii=False,indent=2))
