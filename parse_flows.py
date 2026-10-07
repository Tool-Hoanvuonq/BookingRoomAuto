import sys
import io
import json
from mitmproxy.io import FlowReader
from mitmproxy import http

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

flow_file = "c:/Tool/BookingTour/flows"

print(f"Reading flows from {flow_file}...\n")

flow_count = 0
vinpearl_flows = []

with open(flow_file, "rb") as f:
    reader = FlowReader(f)
    for flow in reader.stream():
        flow_count += 1
        if isinstance(flow, http.HTTPFlow):
            url = flow.request.pretty_url
            if any(k in url.lower() for k in ["vinpearl", "cloudhms", "vpt", "villa"]):
                vinpearl_flows.append(flow)

print(f"Total flows recorded: {flow_count}")
print(f"Vinpearl / CloudHMS flows found: {len(vinpearl_flows)}\n")

print("=" * 30 + " [VINPEARL HTTP FLOWS] " + "=" * 30)

for idx, flow in enumerate(vinpearl_flows):
    req = flow.request
    resp = flow.response
    
    print(f"\n--- [FLOW #{idx+1}] {req.method} {req.pretty_url} ---")
    print(f"Status: {resp.status_code if resp else 'No response'}")
    
    print("\n[REQUEST HEADERS]:")
    for k, v in req.headers.items():
        print(f"  {k}: {v}")
        
    if req.content:
        print("\n[REQUEST BODY]:")
        try:
            print(json.dumps(json.loads(req.content), indent=2, ensure_ascii=False))
        except Exception:
            print(req.content[:500])
            
    if resp and resp.content:
        print("\n[RESPONSE BODY]:")
        try:
            print(json.dumps(json.loads(resp.content), indent=2, ensure_ascii=False)[:600])
        except Exception:
            print(resp.content[:500])
            
    print("-" * 60)
