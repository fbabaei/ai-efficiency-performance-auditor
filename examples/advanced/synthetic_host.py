"""Synthetic protocol fixture, NOT an auditor, model invocation or real capture.

Invoke only through the separately authorized external runner. Tool events below
are deliberately fabricated fixture events, not actual host tool executions.
"""

import json
import sys


request = json.load(sys.stdin)
if request["configuration"]["host_version"] != "synthetic-only":
    raise ValueError("this fixture cannot execute a real host configuration")
print(json.dumps({
    "schema": "auditor-host-session/1", "coverage": "complete",
    "events": [
        {"type": "tool_request", "id": "t1", "tool": "read",
         "arguments": {"path": "synthetic.txt"}},
        {"type": "tool_result", "id": "t1", "success": True,
         "result": {"text": "synthetic fixture response"}},
    ],
    "report": "Synthetic protocol only. Observed tool requests: 1.",
}))
