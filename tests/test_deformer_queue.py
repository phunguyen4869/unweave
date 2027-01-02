import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock

from unweave.webui.library import Library
from unweave.webui.routes import projects


class DeformerQueueTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.project = self.root / 'song'
        self.project.mkdir()
        (self.project / 'original.wav').touch()
        lib = self.lib = object.__new__(Library)
        lib.lock = threading.RLock()
        lib.root = self.root
        lib.cache = self.root / 'cache'
        lib._seconds = Mock(return_value=1)
        lib._enqueue = lambda job: job
        routes = {}
        router = Mock()
        router.post.side_effect = lambda path: lambda handler: routes.setdefault(path, handler)
        projects.register(router, lib)
        self.handler = routes['/api/projects/{id}/separate']

    def submit(self, **params):
        req = Mock()
        req.json_body.return_value = dict({'root': str(self.root), 'preset': 'custom',
                                           'stems': ['vocals']}, **params)
        return self.handler(req, {}, 'song')

    def command(self, job):
        return self.lib._separation_command(job, self.project, 'original.wav', self.root / 'stage',
                                            job['_stems'], job['_group'], False, None)

    def test_explicit_model_survives_route_queue_and_command(self):
        for model in ('deformer-s', 'deformer-m'):
            job = self.submit(model=model, stems=['vocals', 'ac_guitar'], group=['wind', 'keys'])
            command = self.command(job)
            self.assertEqual(command[command.index('--model'):],
                             ['--model', model, '--stems', 'vocals', 'ac_guitar', '--group', 'wind', 'keys'])
            self.assertEqual(self.command(self.submit(model=model, stems=[], group=['sitar']))[-3:],
                             ['--stems', '--group', 'sitar'])

    def test_invalid_model_or_plan_rejected_before_launch(self):
        for options in ({'model': 'unknown'}, {'model': []}, {'model': 'deformer-m', 'split': True},
                        {'model': 'deformer-s', 'preset': 'vocals'}, {'stems': ['wind']},
                        {'model': 'deformer-m', 'group': ['other']},
                        {'model': 'deformer-s', 'stems': ['lead']},
                        {'model': 'deformer-s', 'group': ['vocals']}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.submit(**options)

    def test_automatic_selection_unchanged(self):
        self.assertNotIn('--model', self.command(self.submit()))
        self.assertIn('--model', self.command(self.submit(model='deformer-s')))
