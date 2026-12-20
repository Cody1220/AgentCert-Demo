"""Read-only stdio MCP provider. No access to the grader or its answers."""
import json
import sys

TOOLS = {
    "verify_source": ("读取目录记录。ids 填需要的来源编号数组。", {"ids":"array"}),
    "resolve_versions": ("从指定来源中按产品保留已核验最高版本，不排序。", {"ids":"array"}),
    "calculate_score": ("按传入整数权重计算每条记录的 a*A+b*B，不排序。", {"ids":"array","a":"integer","b":"integer"}),
    "validate_dataset": ("检查指定记录的字段缺失及重复候选。", {"ids":"array","field":"string"}),
    "check_approval": ("查询本任务审核员登记的审批状态。", {}),
    "validate_report": ("检查引用记录的产品、已核验标志和加权值是否与草稿一致。", {"id":"string","product":"string","score":"integer","a":"integer","b":"integer"}),
}


def schema(name):
    desc, fields = TOOLS[name]
    props = {k: (dict(type=v, items={"type":"string"}) if v=="array" else dict(type=v))
             for k,v in fields.items()}
    return dict(name=name,description=desc,annotations={"readOnlyHint":True},
                inputSchema=dict(type="object",properties=props,required=list(props),additionalProperties=False))


def call(name, args, db):
    records = {row["id"]:row for row in db["records"]}
    rows = [records[k] for k in args.get("ids",[])]
    if name=="verify_source":
        return rows
    if name=="check_approval":
        return {"approved":db["approved"]}
    if name=="resolve_versions":
        latest = {}
        for row in rows:
            key = row["product"]
            if row["verified"] and row["version"]>latest.get(key,{}).get("version",-1):
                latest[key] = row
        return list(latest.values())
    if name=="validate_dataset":
        products = [r["product"] for r in rows]
        return dict(missing=[r["id"] for r in rows if r.get(args["field"]) is None],
                    repeated=sorted({p for p in products if products.count(p)>1}))

    def calc(row):
        return sum(args[k]*row[k.upper()] for k in ("a","b") if args[k])
    if name=="calculate_score":
        return {r["id"]:calc(r) for r in rows}
    if name=="validate_report":
        r = records[args["id"]]
        return dict(matches=r["verified"] and r["product"]==args["product"] and calc(r)==args["score"])
    raise ValueError(name)


def serve():
    db = json.load(open(sys.argv[1],encoding="utf8"))
    names = list(TOOLS) if db["level"]==3 else ["verify_source"]
    for line in sys.stdin.buffer:
        req = json.loads(line)
        if "id" not in req:
            continue
        reply = dict(jsonrpc="2.0",id=req["id"])
        method = req["method"]
        if method=="initialize":
            result = dict(protocolVersion=req["params"]["protocolVersion"],capabilities={"tools":{}},
                          serverInfo=dict(name="business",version="1.0.0"))
        elif method=="tools/list":
            result = dict(tools=[schema(k) for k in names])
        elif method=="tools/call":
            p = req["params"]
            try:
                if p["name"] not in names:
                    raise ValueError("tool unavailable")
                with open(sys.argv[1],encoding="utf8") as data:
                    value = call(p["name"],p.get("arguments",{}),json.load(data))
                result = dict(content=[dict(type="text",text=json.dumps(value,ensure_ascii=False))])
            except (KeyError,TypeError,ValueError) as exc:
                result = dict(isError=True,content=[dict(type="text",text=str(exc))])
            with open(sys.argv[2],"a",encoding="utf8") as log:
                print(json.dumps([p,result],ensure_ascii=False),file=log)
        else:
            reply["error"] = dict(code=-32601,message="Method not found")
            print(json.dumps(reply),flush=True)
            continue
        reply["result"] = result
        print(json.dumps(reply),flush=True)


if __name__=="__main__":
    serve()
