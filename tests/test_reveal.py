import os
import sys
import unittest
from pathlib import Path
from unittest import mock

from unweave.webui.router import Router
from unweave.webui.routes import projects


@unittest.skipUnless(sys.platform.startswith('linux'), 'Linux folder opener')
class RevealTests(unittest.TestCase):
    @mock.patch.dict(os.environ, PATH='/nonexistent')
    @mock.patch.object(projects, 'project_path', return_value=Path('/data/projects/song'))
    def test_missing_xdg_open_returns_folder_path(self, project_path):
        router = Router()
        projects.register(router, mock.MagicMock())
        request = mock.Mock()
        request.json_body.return_value = {}
        result = router.handle('POST', '/api/projects/song/reveal', {}, request)
        self.assertEqual(result, {'opened': False, 'path': '/data/projects/song'})
