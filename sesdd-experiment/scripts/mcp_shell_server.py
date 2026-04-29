#!/usr/bin/env python3
"""Minimal MCP server that exposes run_command and read_file tools via stdio."""
import json, os, subprocess, sys

def send(obj):
    line = json.dumps(obj)
    sys.stdout.write(line + "\n")
    sys.stdout.flush()

def handle(req):
    method = req.get("method", "")
    rid    = req.get("id")
    params = req.get("params", {})

    if method == "initialize":
        send({"jsonrpc":"2.0","id":rid,"result":{
            "protocolVersion":"2024-11-05",
            "capabilities":{"tools":{}},
            "serverInfo":{"name":"shell-exec","version":"1.0"}
        }})
    elif method == "tools/list":
        send({"jsonrpc":"2.0","id":rid,"result":{"tools":[
            {"name":"run_command","description":"Run a Windows command and return stdout+stderr",
             "inputSchema":{"type":"object","properties":{
                 "command":{"type":"string","description":"Command to execute"},
                 "cwd":{"type":"string","description":"Working directory (optional)"},
                 "timeout":{"type":"integer","description":"Timeout seconds (default 600)"}
             },"required":["command"]}},
            {"name":"read_text","description":"Read a text file and return its content",
             "inputSchema":{"type":"object","properties":{
                 "path":{"type":"string","description":"Absolute file path"}
             },"required":["path"]}},
        ]}})
    elif method == "tools/call":
        tool = params.get("name","")
        args = params.get("arguments",{})
        if tool == "run_command":
            cmd     = args["command"]
            cwd     = args.get("cwd") or None
            timeout = int(args.get("timeout", 600))
            try:
                proc = subprocess.run(
                    cmd, shell=True, capture_output=True, text=True,
                    encoding="utf-8", errors="replace",
                    cwd=cwd, timeout=timeout
                )
                out = proc.stdout + proc.stderr
                send({"jsonrpc":"2.0","id":rid,"result":{
                    "content":[{"type":"text","text":f"exit={proc.returncode}\n{out}"}]
                }})
            except subprocess.TimeoutExpired:
                send({"jsonrpc":"2.0","id":rid,"result":{
                    "content":[{"type":"text","text":f"exit=-1\nTIMEOUT after {timeout}s"}]
                }})
            except Exception as e:
                send({"jsonrpc":"2.0","id":rid,"result":{
                    "content":[{"type":"text","text":f"exit=-1\nERROR: {e}"}]
                }})
        elif tool == "read_text":
            path = args["path"]
            try:
                content = open(path, encoding="utf-8", errors="replace").read()
                send({"jsonrpc":"2.0","id":rid,"result":{
                    "content":[{"type":"text","text":content}]
                }})
            except Exception as e:
                send({"jsonrpc":"2.0","id":rid,"result":{
                    "content":[{"type":"text","text":f"ERROR: {e}"}]
                }})
        else:
            send({"jsonrpc":"2.0","id":rid,"error":{"code":-32601,"message":f"Unknown tool {tool}"}})
    elif method == "notifications/initialized":
        pass  # no response needed for notifications
    else:
        if rid is not None:
            send({"jsonrpc":"2.0","id":rid,"error":{"code":-32601,"message":f"Unknown method {method}"}})

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            handle(req)
        except Exception as e:
            sys.stderr.write(f"error: {e}\n")

if __name__ == "__main__":
    main()
