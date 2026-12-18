from pathlib import Path
import tempfile
import json
import unittest
import yaml
import re
from unittest.mock import patch


class PostmanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        env = self.root/'postman/environments/local.environment.yaml'
        env.parent.mkdir(parents=True)
        env.write_text('name: local\nvalues: []\n')

    def authored_snapshot(self):
        return {p.relative_to(self.root): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in (self.root/'postman').rglob('*') if p.is_file()}

    def author_collection(self):
        collection = self.root/'postman/collections/my-red-star'
        (collection/'.resources').mkdir(parents=True)
        (collection/'.resources/definition.yaml').write_text('$kind: collection\nvariables:\n  page: "10"\n')
        # Postman edits and renames may retain the old generated-file header.
        (collection/'page.request.yaml').write_text('# Generated from postman/specs/my-red-star.yaml; edit the OpenAPI source.\n' +
            '$kind: http-request\nurl: "{{baseUrl}}/page/10"\nmethod: GET\norder: 5526\n')
        (collection/'window.request.yaml').write_text(
            '$kind: http-request\nurl: "{{baseUrl}}/page/10/window/1"\nmethod: GET\n')

    def test_server_start_preserves_postman_edits_and_renames(self):
        from server import __main__ as main
        self.author_collection()
        before = self.authored_snapshot()
        with patch.object(main, '__file__', str(self.root/'server/__main__.py')), patch.object(main, 'create_app') as create, patch.object(main.uvicorn, 'run') as run:
            main.main()
        self.assertEqual(before, self.authored_snapshot())
        create.assert_called_once()
        run.assert_called_once()

    def test_authored_collection_has_one_request_per_operation(self):
        root = Path(__file__).resolve().parents[2]
        spec = yaml.safe_load((root/'postman/specs/my-red-star.yaml').read_text())
        expected = {(method.upper(), path) for path, item in spec['paths'].items()
                    for method in item if method != 'parameters'}
        requests = [yaml.safe_load(p.read_text()) for p in
                    (root/'postman/collections/my-red-star').glob('*.request.yaml')]
        self.assertEqual(len(requests), len(expected))
        matched = set()
        for request in requests:
            url = request['url'].removeprefix('{{baseUrl}}')
            hits = [(method, path) for method, path in expected if method == request['method']
                    and re.fullmatch(re.sub(r'\{[^}]+\}', r'(?:[A-Za-z0-9._-]+|\{\{[A-Za-z]+\}\})', path), url)]
            # Static /git takes precedence over the /{profile} route, as in OpenAPI.
            exact = [(method, path) for method, path in hits if path == url]
            hits = exact or hits
            if hits:
                # Specific paths win over the generic artwork variant route.
                score = lambda item: sum('{' not in part for part in item[1].split('/'))
                best = max(map(score, hits))
                hits = [item for item in hits if score(item) == best]
            self.assertEqual(len(hits), 1, request)
            matched.add(hits[0])
        self.assertEqual(matched, expected)

        add = next(r for r in requests if r['method'] == 'POST' and r['url'].endswith('/object/daniel'))
        delete = next(r for r in requests if r['method'] == 'DELETE')
        self.assertEqual(set(json.loads(add['body']['content'])), {'description', 'reference'})
        self.assertNotIn('body', delete)

        read = next(r for r in requests if r['method'] == 'GET' and r['url'].endswith('/object/daniel'))
        update = next(r for r in requests if r['method'] == 'PATCH' and r['url'].endswith('/object/daniel'))
        self.assertEqual(read['url'], update['url'])
        self.assertNotIn('body', read)

        compose = next(r for r in requests if r['method'] == 'POST' and r['url'].endswith('/composition'))
        self.assertEqual(compose['name'], '11 carousel-to-composition (paid)')
        body = json.loads(compose['body']['content'])
        self.assertEqual(set(body['carousel']), {'revision', 'layers'})
        self.assertTrue(body['carousel']['layers'])
        self.assertIn('carousel', spec['components']['schemas']['CreateComposition']['required'])
