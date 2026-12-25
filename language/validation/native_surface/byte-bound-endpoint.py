import json,sys
r=json.load(sys.stdin)
print(json.dumps({"value":"echo:"+r["arguments"][0]}))
# byte-change
