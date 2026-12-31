import copy
import os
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
            if os.name == "posix":  # Windows has no owner-only mode bits; the folder ACL applies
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

    def test_revision_and_unconditional_overwrite_are_rejected(self):
        previous = self.ram.get(self.key)
        self.ram.note(self.key, 'tempo', 'first', expected=self.digest,
                      revision=previous['revision'])
        self.assertRaises(schema.CardError, self.ram.note, self.key, 'key', 'stale',
                          expected=self.digest, revision=previous['revision'])
        self.assertRaises(schema.CardError, self.ram.put, self.card)
        self.assertEqual(self.ram.get(self.key)['notes'], {'tempo': 'first'})

    def test_failed_save_does_not_publish_incomplete_snapshot(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp).resolve()
            with patch('appatlas.personal.os.fsync', side_effect=OSError('disk failure')):
                self.assertRaises(OSError, self.ram.save, self.key, folder)
            self.assertEqual(list(folder.iterdir()), [])


class PersonalSessionTests(unittest.TestCase):
    def test_same_process_import_edit_search_and_reopen(self):
        import base64
        import json
        import subprocess
        import sys

        from appatlas.personal_cli import Session

        raw = package.build(ITEM['card'], ITEM['receipts'])
        key = ITEM['card']['id']
        with tempfile.TemporaryDirectory() as tmp:
            session = Session('fixture-owner', Path(tmp).resolve())
            session.call('import', {'package_base64': base64.b64encode(raw).decode(),
                                    'sha256': schema.digest(raw)})
            before = session.call('get', {'card_id': key})
            session.call('note', {'card_id': key, 'action': 'tempo', 'text': 'Testnotiz sofort',
                                 'digest': before['digest'], 'revision': before['revision']})
            self.assertEqual(session.call('find', {'query': 'Testnotiz'})[0]['action'], 'tempo')
            self.assertRaises(schema.CardError, session.call, 'note', {
                'card_id': key, 'action': 'key', 'text': 'Veraltet', 'digest': before['digest'],
                'revision': before['revision']})
            name = session.call('save', {'card_id': key})['filename']
            inputs = [{'id': 1, 'operation': 'load', 'args': {'filename': name}},
                      {'id': 2, 'operation': 'find', 'args': {'query': 'Testnotiz'}},
                      {'id': 3, 'operation': 'load', 'args': {'filename': '../escape.json'}},
                      {'id': 4, 'operation': 'get', 'args': {'card_id': key}},
                      {'id': 5, 'operation': 'export', 'args': {'card_id': key}}]
            run = subprocess.run([sys.executable, '-m', 'appatlas', 'personal',
                                  '--owner', 'fixture-owner', '--folder', str(Path(tmp).resolve())], cwd=ROOT,
                                 input='\n'.join(json.dumps(r) for r in inputs)+'\n',
                                 text=True, capture_output=True, check=True)
            replies = [json.loads(r) for r in run.stdout.splitlines()]
            self.assertEqual(len(replies), len(inputs))
            self.assertTrue(replies[0]['success'])
            self.assertEqual(replies[1]['value'][0]['action'], 'tempo')
            self.assertFalse(replies[2]['success'])
            self.assertEqual(replies[3]['value']['notes']['tempo'], 'Testnotiz sofort')
            self.assertTrue(replies[4]['value']['filename'].endswith('000002.json'))

    def test_removed_hints_disappear_from_postings(self):
        from appatlas.personal_cli import Session

        session = Session('fixture', Path('/unused'))
        ram = session.workspace
        key = ITEM['card']['id']
        digest = ram.put(ITEM['card'], receipts=ITEM['receipts'])
        ram.note(key, 'tempo', 'Abgelaufener Hinweis', expected=digest)
        self.assertTrue(ram.find('Abgelaufener'))
        ram.note(key, 'tempo', 'Aktueller Hinweis', expected=digest)
        self.assertFalse(ram.find('Abgelaufener'))
        self.assertTrue(ram.find('Aktueller'))
        host = {**ITEM['receipts'][0]['host'], 'app_id': ITEM['card']['app']['id'],
                'adapters': {'macos.logic': ITEM['receipts'][0]['adapter']['sha256']}}
        result = session.call('describe', {'card_id': key, 'action': 'tempo', 'host': host})
        self.assertFalse(result['execution_authorized'])
        self.assertIn('color', result['routes'][0])
        self.assertEqual(result['action']['effect'], 'read')

    def test_workflow_keeps_exact_route_digest(self):
        from unittest.mock import patch

        ram = personal.Workspace('fixture')
        card = copy.deepcopy(ITEM['card'])
        action = card['actions'][0]
        alternative = {**copy.deepcopy(action['routes'][0]), 'id': 'alternative'}
        action['routes'].append(alternative)
        ram.put(card)
        step = {'id': 'one', 'card': card['id'], 'action': action['id'], 'after': [],
                'digest': schema.action_digest(card, action, alternative),
                'params': {'project': '/synthetic/Test.logicx'}}
        with patch.object(ram, 'routes', return_value=[
                {'route': action['routes'][0]['id'], 'usable_evidence': True},
                {'route': 'alternative', 'usable_evidence': True}]):
            plan = ram.workflow([step], {})
        self.assertEqual(plan['steps'][0]['selected_route'], 'alternative')
        self.assertEqual(len(plan['steps'][0]['routes']), 1)
