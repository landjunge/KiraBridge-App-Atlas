import copy
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from appatlas import package, personal, schema

ROOT = Path(__file__).resolve().parents[1]
ITEM = package.read(ROOT / 'dist/macos/macos.com.apple.logic10.project-2.kbcard')


class PersonalTests(unittest.TestCase):
    def setUp(self):
        self.card = copy.deepcopy(ITEM['card'])
        self.key = self.card['id']
        self.ram = personal.Workspace('test-owner')
        self.digest = self.ram.put(self.card, receipts=ITEM['receipts'])

    def test_edit_notes_immediate_and_stale_contract(self):
        self.ram.note(self.key, 'tempo', 'Robot Luecke Vorbedingung', expected=self.digest)
        self.assertEqual(self.ram.find('Robot Vorbedingung')[0]['action'], 'tempo')
        changed = copy.deepcopy(self.card)
        changed['actions'][0]['title'] = 'Schneller Tempoleser'
        changed['actions'][0]['capability'] = 'project.tempo.changed'
        self.ram.edit(self.key, changed, expected=self.digest)
        self.assertEqual(self.ram.find('Tempoleser')[0]['action'], 'tempo')
        host = {**ITEM['receipts'][0]['host'], 'app_id': self.card['app']['id'],
                'adapters': {'macos.logic': ITEM['receipts'][0]['adapter']['sha256']}}
        self.assertTrue(self.ram.routes(self.key, 'tempo', host)[0]['status'] == 'unverified')
        self.assertRaises(schema.CardError, self.ram.edit, self.key, self.card,
                          expected=self.digest)
        self.assertEqual(ITEM['card'], self.card)

    def test_concurrent_save_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve() / 'personal'
            with ThreadPoolExecutor(max_workers=4) as pool:
                paths = list(pool.map(lambda _: self.ram.save(self.key, folder), range(12)))
            self.assertEqual(len(set(paths)), 12)
            self.assertEqual(len(list(folder.glob('*.json'))), 12)
            self.assertTrue(self.ram.export(self.key, folder).name.endswith('000013.json'))
            self.assertTrue(all(p.stat().st_mode & 0o777 == 0o600 for p in paths))

    def test_merge_and_conflict(self):
        changed = copy.deepcopy(self.card)
        changed['actions'][0]['title'] = 'Lokale Aenderung'
        self.ram.edit(self.key, changed, expected=self.digest)
        incoming = copy.deepcopy(self.card)
        incoming['actions'][1]['title'] = 'Importierte Aenderung'
        result = self.ram.merge(self.key, self.card, incoming, expected=schema.digest(changed))
        self.assertFalse(result['conflicts'])
        incoming['actions'][0]['title'] = 'Konflikt'
        old = self.ram.get(self.key)
        result = self.ram.merge(self.key, self.card, incoming, expected=old['digest'])
        self.assertTrue(result['conflicts'])
        self.assertEqual(self.ram.get(self.key), old)
        self.assertEqual(personal.merge({'x': 1}, {}, {'x': 1})['card'], {})

    def test_import_hash_and_owner_isolation(self):
        raw = package.build(self.card, ITEM['receipts'])
        other = personal.Workspace('other-owner')
        self.assertRaises(schema.CardError, other.import_package, raw, expected_sha256='0'*64)
        other.import_package(raw, expected_sha256=schema.digest(raw))
        self.assertTrue(other.find('tempo'))
        self.assertFalse(other.find('privaterhinweis'))
        self.ram.note(self.key, 'tempo', 'privaterhinweis', expected=self.digest)
        self.assertFalse(other.find('privaterhinweis'))
        self.assertRaises(schema.CardError, other.import_package, raw,
                          expected_sha256=schema.digest(raw))

    def test_roundtrip_snapshot_and_bound_workflow(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self.ram.save(self.key, Path(tmp).resolve())
            restored = personal.Workspace('test-owner')
            restored.load(path)
            self.assertEqual(restored.get(self.key), self.ram.get(self.key))
            self.assertRaises(schema.CardError, personal.Workspace('stranger').load, path)
        action = self.card['actions'][0]
        step = {'id': 'first', 'card': self.key, 'action': action['id'],
                'digest': schema.action_digest(self.card, action, action['routes'][0]),
                'after': [], 'params': {'project': '/synthetic/Test.logicx'}}
        host = {**ITEM['receipts'][0]['host'], 'app_id': self.card['app']['id'],
                'adapters': {'macos.logic': ITEM['receipts'][0]['adapter']['sha256']}}
        self.assertEqual(self.ram.workflow([step], host)['steps'][0]['routes'][0]['priority'], 0)
        self.assertRaises(schema.CardError, self.ram.workflow, [step, step], host)
        step['digest'] = '0'*64
        self.assertRaises(schema.CardError, self.ram.workflow, [step], host)
