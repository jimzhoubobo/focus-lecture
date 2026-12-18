"""Check the server using this installation's key, never printing it."""
from http.client import HTTPConnection
from pathlib import Path
key=(Path(__file__).resolve().parents[1]/'extension/key.js').read_text().split('"')[1]
c=HTTPConnection('127.0.0.1',18633,timeout=5)
c.request('GET','/health',headers={'X-Focus':key})
r=c.getresponse()
if r.status!=200 or r.read()!=b'focus-lecture ready':
    raise SystemExit(f'服务不匹配，请检查端口、版本和安装目录 (HTTP {r.status})')
print('focus-lecture ready')
