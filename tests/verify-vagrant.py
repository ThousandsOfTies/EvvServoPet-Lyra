"""Exercise this Product through its loopback simulator; never select a board."""
import hashlib
import json
from pathlib import Path
import time
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
PRODUCT=json.loads((ROOT/'product.json').read_text(encoding='utf-8'))
PORT=int(next(s for s in PRODUCT['simulation']['snapshot']['services'] if s['name']=='panel')['environment']['GAR_PANEL_PORT'])
BASE='http://127.0.0.1:'+str(PORT)
def request(path,value=None,raw=False):
    data=None if value is None else json.dumps(value).encode()
    req=urllib.request.Request(BASE+path,data=data,headers={'Content-Type':'application/json'} if data else {})
    with urllib.request.urlopen(req,timeout=8) as response:body=response.read()
    return body if raw else json.loads(body)
def wait(test,timeout=12):
    deadline=time.monotonic()+timeout
    while time.monotonic()<deadline:
        value=test()
        if value:return value
        time.sleep(.05)
    raise AssertionError('The retained App/device path did not produce the expected result')
checks={}

health=request('/api/simulation')
assert health['backend']=='VirtualBox / C / CUSE I2C' and health['buildId']
try:
    request('/api/simulation',{'action':'neutral'})
    pwm=wait(lambda:next((c for c in request('/api/state')['i2c']['pca9685']['channels'][:4] if not c['fullOff']),None))
    checks['native_neutral_pwm']=pwm
    request('/api/simulation',{'action':'air-walk'})
    wait(lambda:request('/api/simulation')['running'])
    checks['native_air_walk_started']=True
finally:
    request('/api/simulation',{'action':'stop'})
wait(lambda:not request('/api/simulation')['running'] and all(c['fullOff'] for c in request('/api/state')['i2c']['pca9685']['channels']))
checks['stop_all_pwm_off']=True

print(json.dumps({'ok':True,'checks':checks,'scope':'virtual App and device control only; no physical or external service evaluation'}))
