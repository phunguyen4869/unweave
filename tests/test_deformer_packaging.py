import threading
import tomllib
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from unweave import setup_env

ROOT = Path(__file__).resolve().parents[1]


class DeformerPackagingTests(unittest.TestCase):
    def test_source_and_first_run_share_git_free_pin(self):
        source = tomllib.loads((ROOT / 'pyproject.toml').read_text())['project']['optional-dependencies']
        self.assertIn('separation', source['full'][0])
        requirements = setup_env.stage_requirements('separation')
        self.assertEqual(source['separation'] + source['guitars'], requirements)
        self.assertRegex('\n'.join(source['separation']),
                         r'deformer-infer @ https://github.com/openmirlab/deformer-infer/archive/[a-f0-9]{40}\.zip')

    def test_docker_uses_same_index_for_torch_pair(self):
        self.assertRegex((ROOT / 'Dockerfile').read_text(), r'--index-url "\$TORCH_INDEX_URL" .*torch.*torchaudio')

    def test_existing_install_adds_deformer_without_forcing_torch_reinstall(self):
        installed = {'audio_separator', 'torchaudio'}
        library = SimpleNamespace(lock=threading.Lock(), job=None)

        def install(*args, **kwargs):
            installed.add('deformer_infer')
            return 90

        with patch.object(setup_env.importlib.util, 'find_spec', side_effect=lambda name: name if name in installed else None), \
             patch.object(setup_env, 'torch_ok', return_value=True), \
             patch.object(setup_env, '_ensure_pip'), patch.object(setup_env, '_log'), \
             patch.object(setup_env, '_tick'), patch.object(setup_env, 'ensure_ffmpeg_on_path', return_value=True), \
             patch.object(setup_env, '_pip_install', side_effect=install) as pip, \
             patch.object(setup_env.subprocess, 'run', return_value=SimpleNamespace(returncode=0)) as probe:
            self.assertFalse(setup_env.separation_ok())
            setup_env.run_setup(library, ['separation'])
            self.assertFalse(pip.call_args.kwargs['force'])
            self.assertEqual(probe.call_args.args[0][-1],
                             'import torch, torchaudio, audio_separator, deformer_infer')
            self.assertTrue(setup_env.separation_ok())
            installed.remove('torchaudio')
            self.assertFalse(setup_env.separation_ok())
