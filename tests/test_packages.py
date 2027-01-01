import pathlib, re, tempfile, shutil, unittest, subprocess, sys, os
ROOT=pathlib.Path(__file__).resolve().parents[1]
NAMES=('wall-street-analyst','investment-committee')
class PackageTests(unittest.TestCase):
    def test_independent_packaging(self):
        for name in NAMES:
            other=next(n for n in NAMES if n!=name)
            d=ROOT/'skills'/name
            s=(d/'SKILL.md').read_text()
            front=s.split('---',2)[1]
            self.assertIn('name: '+name,front)
            self.assertIn('description:',front)
            self.assertNotIn(other,s)
            for md in d.rglob('*.md'):
                for tag in re.findall(r'\]\(([^)]+)\)',md.read_text()):
                    if tag.startswith(('http://','https://','#')): continue
                    p=(md.parent/tag.split('#')[0]).resolve()
                    self.assertTrue(p.is_relative_to(d.resolve()),f'{md}: nonlocal link {tag}')
                    self.assertTrue(p.exists(),f'{md}: broken link {tag}')
            with tempfile.TemporaryDirectory() as scratch:
                isolated=pathlib.Path(scratch)/name
                shutil.copytree(d,isolated,ignore=shutil.ignore_patterns('__pycache__'))
                for script in ('market_data.py','finance_checks.py'):
                    p=subprocess.run([sys.executable,str(isolated/'scripts'/script),'--help'],cwd=isolated, capture_output=True,text=True)
                    self.assertEqual(p.returncode,0,p.stderr)
                env={**os.environ,'SKILL_DIR':str(isolated)}
                p=subprocess.run([sys.executable,str(ROOT/'tests'/'test_finance.py')],env=env,cwd=isolated,capture_output=True,text=True)
                self.assertEqual(p.returncode,0,p.stderr)
    def test_common_copy_consistent(self):
        for file in ('scripts/market_data.py','scripts/finance_checks.py','references/data-sources.md'):
            self.assertEqual((ROOT/'skills'/NAMES[0]/file).read_bytes(),(ROOT/'skills'/NAMES[1]/file).read_bytes(),file)
if __name__=='__main__': unittest.main()
