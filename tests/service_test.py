"""Run after setup, without interrupting an existing service."""
import os, sys, threading, unittest
from pathlib import Path
from http.client import HTTPConnection
os.chdir(Path(__file__).resolve().parents[1]/'engine')
sys.path.insert(0,os.getcwd())
import server

class ServiceTest(unittest.TestCase):
    def test_health(self):
        server.key=Path('../extension/key.js').read_text().split('"')[1]
        with server.ThreadingHTTPServer(('127.0.0.1',0),server.Handler) as http:
            thread=threading.Thread(target=http.serve_forever,daemon=True)
            thread.start()
            try:
                for key,status in [('bad',403),(server.key,200)]:
                    c=HTTPConnection(*http.server_address,timeout=5)
                    c.request('GET','/health',headers={'Host':'127.0.0.1:18633','X-Focus':key})
                    r=c.getresponse()
                    self.assertEqual(r.status,status)
                    if status==200:self.assertEqual(r.read(),b'focus-lecture ready')
                    c.close()
            finally:
                http.shutdown()
                thread.join()

if __name__=='__main__':unittest.main()
