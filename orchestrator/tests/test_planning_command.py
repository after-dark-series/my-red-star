"""Make aliases and saved environment precedence without credentials or network."""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]

class PlanningCommandTests(unittest.TestCase):
    def test_aliases_select_same_stage_and_explicit_environment_wins(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            for name in ('scripts','.venv/bin','artifacts'): (root/name).mkdir(parents=True)
            shutil.copyfile(ROOT/'Makefile',root/'Makefile')
            for script in ['orchestrator','pages','windows']:
                shutil.copy2(ROOT/f'scripts/{script}.sh',root/f'scripts/{script}.sh')
            (root/'artifacts/.env').write_text('ORCHESTRATOR_PAGE=9\nORCHESTRATOR_DRY_RUN=false\nORCHESTRATOR_MODEL=saved-model\nOPENAI_API_KEY=secret-sentinel\n')
            python=root/'.venv/bin/python'
            python.write_text('#!/bin/sh\nprintf "%s\\n" "$1" "$2" "$3" "$ORCHESTRATOR_PAGE" "$ORCHESTRATOR_DRY_RUN" "$ORCHESTRATOR_MODEL"\n')
            python.chmod(0o755)
            for target,stage in [('pages','pages'),('chapter-to-pages','pages'),('chapters-to-pages','pages'),('windows','windows'),('pages-to-windows','windows')]:
                result=subprocess.run(['make',target,'ORCHESTRATOR_PAGE=2','ORCHESTRATOR_DRY_RUN=true'],cwd=root,
                    env={'PATH':os.environ['PATH']},capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertEqual(result.stdout.splitlines(),['-m',f'orchestrator.{stage}','','2','true','saved-model'])
                self.assertNotIn('secret-sentinel',result.stdout+result.stderr)

    def test_image_commands_reach_named_modules_with_env_overrides(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            for name in ('scripts','.venv/bin','artifacts'):(root/name).mkdir(parents=True)
            shutil.copyfile(ROOT/'Makefile',root/'Makefile')
            for name in ('image-pipeline','composition','object','decomposition'):
                shutil.copy2(ROOT/f'scripts/{name}.sh',root/f'scripts/{name}.sh')
            (root/'artifacts/.env').write_text('OPENAI_PAGE=9\nOPENAI_WINDOW=2\nOPENAI_DRY_RUN=false\nOPENAI_OBJECT_CONTEXT_IMAGE=saved.png\nOPENAI_API_KEY=secret-sentinel\n')
            python=root/'.venv/bin/python';python.write_text('#!/bin/sh\nprintf "%s\\n" "$1" "$2" "$OPENAI_PAGE" "$OPENAI_WINDOW" "$OPENAI_DRY_RUN" "$OPENAI_OBJECT_CONTEXT_IMAGE"\n');python.chmod(0o755)
            for target,stage in [('composition','composition'),('xml-to-composition','composition'),('yaml-to-composition','composition'),('object','object'),('xml-to-object','object'),('yaml-to-object','object'),('decomposition','decomposition')]:
                result=subprocess.run(['make',target,'OPENAI_PAGE=8','OPENAI_WINDOW=4','OPENAI_DRY_RUN=true','OPENAI_OBJECT_CONTEXT_IMAGE='],cwd=root,env={'PATH':os.environ['PATH']},capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertEqual(result.stdout.splitlines(),['-m',f'orchestrator.{stage}','8','4','true',''])
                self.assertNotIn('secret-sentinel',result.stdout+result.stderr)

    def test_utility_make_commands_use_matching_shell_and_python_names(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            for name in ('scripts','.venv/bin','artifacts','orchestrator'):(root/name).mkdir(parents=True)
            shutil.copyfile(ROOT/'Makefile',root/'Makefile')
            (root/'artifacts/.env').write_text('RENDER_PAGE=page9\nOPENAI_API_KEY=secret-sentinel\n')
            (root/'orchestrator/images.py').touch()
            python=root/'.venv/bin/python';python.write_text('#!/bin/sh\nif [ "$1" = "-c" ]; then exit 0; fi\nprintf "%s\\n" "$1" "$2"\n');python.chmod(0o755)
            for name in ('background','sandbox','unzip','render','openai'):
                shutil.copy2(ROOT/f'scripts/{name}.sh',root/f'scripts/{name}.sh')
                result=subprocess.run(['make',name],cwd=root,env={'PATH':os.environ['PATH']},capture_output=True,text=True)
                self.assertEqual(result.returncode,0,result.stderr)
                self.assertEqual(result.stdout.splitlines(),['-m',f'orchestrator.{name}'])
                self.assertNotIn('secret-sentinel',result.stdout+result.stderr)
