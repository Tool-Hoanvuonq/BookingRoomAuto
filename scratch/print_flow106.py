from mitmproxy.io import FlowReader
from mitmproxy import http
import json

with open('flows', 'rb') as f:
    reader = FlowReader(f)
    for idx, flow in enumerate(reader.stream()):
        if idx == 105: # Flow 106 (0-indexed 105)
            print(f'=== FLOW #{idx+1}: {flow.request.method} {flow.request.pretty_url} ===')
            print('Request Headers:')
            for k, v in flow.request.headers.items():
                print(f'  {k}: {v}')
            if flow.request.content:
                print('Request Body JSON:')
                try:
                    print(json.dumps(json.loads(flow.request.content), indent=2, ensure_ascii=False))
                except Exception:
                    print(flow.request.content)
            if flow.response and flow.response.content:
                print('Response Body JSON:')
                try:
                    print(json.dumps(json.loads(flow.response.content), indent=2, ensure_ascii=False))
                except Exception:
                    print(flow.response.content[:500])
