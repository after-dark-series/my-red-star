"""Actual book quality debt. Intentionally NOT part of make test or commit hooks.

Run make test-print-quality to see real failures; use the report target to continue.
"""
import os
from pathlib import Path
import unittest
from render.resolution import audit_page

ROOT=Path(__file__).resolve().parents[1]


class BookPrintQualityTests(unittest.TestCase):
    def test_visible_sources_meet_xml_minimum(self):
        selected=os.environ.get('PRINT_PAGE','all').removeprefix('page')
        paths=sorted((ROOT/'02_pages').glob('page*.xml')) if selected=='all' else [ROOT/'02_pages'/f'page{selected}.xml']
        if not paths:
            self.skipTest('No authored pages yet; print quality starts with the first page.')
        for path in paths:
            with self.subTest(page=path.stem):
                result=audit_page(ROOT,path)
                # Prose-only future pages are not raster pages ready for this check.
                if not result['has_artwork']:
                    continue
                failures=result['failures']+result['metadata_failures']
                self.assertFalse(failures, '\n'+'\n'.join(failures))
