"""Build artifact identity under actual concurrent compiler invocations."""
import concurrent.futures
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from primordial.general import check_source
from primordial.frontend import Diagnostic
from primordial.native_backend import compile_program,path_remap,reported_remap,target_root

class NativeBuildTests(unittest.TestCase):
    def test_portable_target_default_and_override(self):
        with patch.dict(os.environ,{},clear=True):
            self.assertEqual(target_root(),Path(tempfile.gettempdir())/'primordial-native-cache'/str(os.getuid())/'target')
        with patch.dict(os.environ,{'PRIMORDIAL_CARGO_TARGET_DIR':'custom-cache'}):self.assertEqual(target_root(),Path('custom-cache').resolve())
    def test_reported_remap_hides_the_home_directory_but_rustc_keeps_exact_prefixes(self):
        home=Path.home()
        with patch.dict(os.environ,{'CARGO_HOME':str(home/'.cargo')}):
            remap=path_remap(home/'checkout'/'language'/'primordial'/'native_src',Path('/private/tmp/primordial-native-readiness/target/program-build'))
        self.assertIn(str(home/'.cargo'/'registry'/'src'),remap,'rustc flags need the exact absolute registry prefix')
        self.assertEqual('/primordial-build/native_src',remap[str(home/'checkout'/'language'/'primordial'/'native_src')])
        report=reported_remap(remap)
        self.assertEqual(sorted(remap.values()),sorted(report.values()))
        self.assertEqual('/primordial-build/registry',report['~/.cargo/registry/src'])
        self.assertEqual('/primordial-build/native_src',report['~/checkout/language/primordial/native_src'])
        self.assertEqual('/primordial-build/program',report['/private/tmp/primordial-native-readiness/target/program-build'])
        for spelling in report:
            self.assertFalse(spelling.startswith(str(home)),spelling)
        # Prefixes outside the home directory are reported verbatim; a sibling that merely shares the prefix text is not clipped.
        sibling=str(home)+'-other/native_src'
        self.assertEqual({sibling:'/primordial-build/native_src','/opt/stage':'/primordial-build/program'},
                         reported_remap({sibling:'/primordial-build/native_src','/opt/stage':'/primordial-build/program'}))
    def test_concurrent_actual_artifact_identity(self):
        with tempfile.TemporaryDirectory(prefix='primordial-build-race-') as td:
            root=Path(td);programs=[check_source('module main;task main()->I64 effects[]{return '+str(n)+';}') for n in [123,987]]
            def build(index):return compile_program(programs[index],root/str(index))
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as workers:results=list(workers.map(build,range(2)))
            for index,want in enumerate([123,987]):
                result=subprocess.run([str(root/str(index))],capture_output=True,text=True,env={**os.environ,'PATH':'/nonexistent'},timeout=20)
                self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                value=json.loads(result.stdout);self.assertEqual(value['value'],want);self.assertEqual(value['closure_hash'],results[index]['closure_hash'])
    def test_output_collision_rejected_before_build(self):
        program=check_source('module main;task main()->I64 effects[]{return 1;}')
        with tempfile.TemporaryDirectory() as td:
            output=Path(td)/'binary'
            with self.assertRaises(Diagnostic) as got:compile_program(program,output,emit_ir=output)
            self.assertEqual(got.exception.code,'E_HOST_IO');self.assertFalse(output.exists())
            output.write_bytes(b'preserve')
            with self.assertRaises(Diagnostic):compile_program(program,output)
            self.assertEqual(output.read_bytes(),b'preserve')

if __name__=='__main__':unittest.main()
