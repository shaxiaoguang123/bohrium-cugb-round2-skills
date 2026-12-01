"""Collect actual workorder requirements and file identities without inferring answers."""
import argparse,hashlib,json
from pathlib import Path
def leaves(value,path=""):
    if isinstance(value,(dict,list)):
        entries=value.items() if isinstance(value,dict) else enumerate(value)
        if not value:yield path,value
        for k,v in entries:
            token=str(k).replace("~","~0").replace("/","~1")
            yield from leaves(v,path+"/"+token)
    else:yield path,value
def inspect(root):
    case=json.loads((root/"case.json").read_text())
    orders=[];files=[]
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.is_symlink():continue
        rel=path.relative_to(root).as_posix()
        files.append(dict(path=rel,bytes=path.stat().st_size))
        if "workorder" in path.name.lower() and path.suffix.lower()==".json":
            orders.extend(dict(file=rel,pointer=k,value=v) for k,v in leaves(json.loads(path.read_text())))
    return dict(case_id=case["case_id"],output_contract=case["output_contract"],workorder=orders,files=files)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("input",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    a.out.write_text(json.dumps(inspect(a.input),ensure_ascii=False,indent=2))
