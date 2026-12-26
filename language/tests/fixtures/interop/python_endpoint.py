# SPDX-License-Identifier: AGPL-3.0-or-later
"""Executable local ABI fixture. No real provider/network account."""
import json
from pathlib import Path
import sys
import time
request=json.load(sys.stdin)
with Path(sys.argv[1]).open('a') as log: log.write('python-call\n')
assert request['abi']=='primordial-foreign-1'
value=request['arguments'][0]
if value=='protocol': print('not-json'); raise SystemExit(0)
if value=='exit': raise SystemExit(7)
if value=='timeout': time.sleep(10)
if value=='overlap': time.sleep(.2)
if value=='oversize': print('x'*200000); raise SystemExit(0)
if value=='malformed': value=3
elif value=='forged': value={'$opaque':'Artifact<Text>','id':'sha256:'+'0'*64,'verified':True}
elif value=='duplicate': print('{"value":"first","value":"second"}'); raise SystemExit(0)
elif isinstance(value,str): value='observed:'+value
print(json.dumps({'value':value}))
