"""Exercise DeFormer routing without installing torch or downloading checkpoints."""

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

from unweave import cli
from unweave.audio import pipeline


class DeFormerTests(unittest.TestCase):
    def test_models_are_opt_in_and_cli_accepts_upstream_slots(self):
        stems = ('drums', 'bass', 'vocals', 'piano', 'ac_guitar', 'e_guitar',
                 'wind', 'pitched_perc', 'keys', 'sitar', 'sfx', 'strings')
        for model in ('deformer-s', 'deformer-m'):
            self.assertEqual(pipeline.select_model(model, None), (model, stems))
            args = cli.parser().parse_args(['separate', '--file', 'song.wav', '--model', model,
                                            '--stems', *stems, '--group', 'sfx'])
            self.assertEqual(tuple(args.stems), stems)
        with self.assertRaises(ValueError):
            pipeline.select_model(None, ['sitar'])

    def test_invalid_plans_fail_before_inference(self):
        for own, group, split in [(None, None, True), (['guitar'], None, False),
                                  (['vocals'], ['other'], False), (['keys'], ['keys'], False)]:
            with self.subTest(own=own), self.assertRaises(ValueError):
                pipeline.resolve_plan('deformer-s', own, group, split)

    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.source = root / 'song.wav'
        self.source.touch()
        self.cache = root / 'cache'
        self.output = root / 'out'
        self.factory = mock.MagicMock()
        session = self.factory.return_value
        session.__enter__.return_value = session
        session.cache_info.return_value = {'cached': False}
        self.stream = session.separate_to_files
        self.enterContext(mock.patch.dict(sys.modules, torch=mock.Mock(),
                                          deformer_infer=SimpleNamespace(DeFormerSession=self.factory)))
        self.enterContext(mock.patch.object(pipeline, 'normalize'))
        self.enterContext(mock.patch.object(pipeline, 'require_runtime'))
        self.log = self.enterContext(contextlib.redirect_stderr(io.StringIO()))

    def test_selective_stream_includes_group_members_but_does_not_publish_them(self):
        def stream(audio, out_dir, *, stems, fmt, gain_db=0.0):
            print('upstream noise')
            self.assertEqual(fmt, 'flac24')
            self.assertCountEqual(stems, ['ac_guitar', 'wind', 'keys'])
            paths = {s: out_dir / f'{s}.flac' for s in stems}
            for path in paths.values():
                path.write_bytes(b'x' * 128)
            return SimpleNamespace(paths=paths)

        self.stream.side_effect = stream
        with mock.patch.object(pipeline, 'mix_stems', side_effect=lambda src, dest: dest.write_bytes(b'x' * 128)), \
                contextlib.redirect_stdout(io.StringIO()) as stdout:
            result = pipeline.separate(str(self.source), self.output, 'deformer-m', self.cache,
                                       stems=['ac_guitar'], group=['wind', 'keys'])
        self.factory.assert_called_once_with('m', device='auto', cache_dir=self.cache / 'deformer')
        self.assertEqual(stdout.getvalue(), '')
        self.assertEqual([p.name for p in result], ['ac_guitar.flac', 'other.flac'])
        self.assertCountEqual([p.name for p in self.output.glob('*.flac')], ['ac_guitar.flac', 'other.flac'])
        settings = json.loads((self.output / 'separation.json').read_text())
        self.assertEqual(settings['model'], 'deformer-m')
        for marker in ('Loading model', 'Downloading ', 'Separating with', 'Writing stems'):
            self.assertIn(marker, self.log.getvalue())

    def test_clipping_retries_attenuated_in_same_loaded_session(self):
        def stream(audio, out_dir, *, stems, fmt, gain_db):
            if not gain_db:
                raise ValueError("vocals.flac: peak 1.250 exceeds full scale for flac24; "
                                 "use gain_db <= -1.94 or format='wav_float32'")
            self.assertAlmostEqual(gain_db, -1.95)
            paths = {s: out_dir / f'{s}.flac' for s in stems}
            for path in paths.values():
                path.write_bytes(b'x' * 128)
            return SimpleNamespace(paths=paths)

        self.stream.side_effect = stream
        result = pipeline.separate(str(self.source), self.output, 'deformer-s', self.cache, stems=['vocals'])
        self.assertEqual([p.name for p in result], ['vocals.flac'])
        self.assertEqual(self.stream.call_count, 2)
        self.factory.assert_called_once()

    def test_missing_output_fails_without_publishing(self):
        self.factory.return_value.cache_info.return_value = {'cached': True}
        self.stream.return_value = SimpleNamespace(paths={})
        with self.assertRaisesRegex(RuntimeError, 'vocals'):
            pipeline.separate(str(self.source), self.output, 'deformer-s', self.cache, stems=['vocals'])
        self.assertFalse(list(self.output.iterdir()))
        self.assertNotIn('Downloading ', self.log.getvalue())
        self.factory.return_value.__exit__.assert_called_once()
