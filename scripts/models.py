"""Install only the pinned files. Reuse validated local files and resume partial downloads."""
from pathlib import Path
import hashlib, json, os, re, secrets, subprocess
os.chdir(Path(__file__).resolve().parents[1])

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

for name, item in json.loads(Path('requirements/models.json').read_text()).items():
    path=Path(name)
    path.parent.mkdir(parents=True,exist_ok=True)
    checksum=item['sha256']
    if path.exists():
        if digest(path)!=checksum:
            raise SystemExit(f'{name} 校验失败，请先移走该文件再重试')
        continue
    print('下载',name,flush=True)
    temp=path.with_name(path.name+'.part')
    cmd=['curl','-q','--proto','=https','-fSL','--retry','4','--connect-timeout','30',
         '--speed-time','90','--speed-limit','100','-o',str(temp),item['url']]
    if temp.exists() and digest(temp)!=checksum:
        status=subprocess.run(cmd[:2]+['-C','-']+cmd[2:])
        if status.returncode not in (0,33,22):
            status.check_returncode()
        if status.returncode:
            subprocess.run(cmd,check=True)
    elif not temp.exists():
        subprocess.run(cmd,check=True)
    if digest(temp)!=checksum:
        raise SystemExit(f'{temp} 校验失败，请移走这个临时文件再重试')
    temp.replace(path)

key=Path('extension/key.js')
if not key.exists():
    with os.fdopen(os.open(key,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),'w') as f:
        f.write('const TOKEN="'+secrets.token_hex(32)+'";\n')
if not re.fullmatch(r'const TOKEN="[a-f0-9]{32,128}";?',key.read_text().strip()):
    raise SystemExit('已有 key.js 格式异常，请检查并备份，安装器不会覆盖')
print('模型校验通过，本机密钥就绪。')
