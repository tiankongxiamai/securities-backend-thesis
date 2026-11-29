"""Run from project root: python -m unittest discover -s tests -p 'test_phase6*.py' -v"""
import unittest
import uuid
from experiments.phase6.adapters import SQLiteV2, BlockchainV2, ZERO_ADDRESS


class BusinessParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chain = BlockchainV2()
        cls.alice, cls.bob, cls.other = cls.chain.w3.eth.accounts[:3]
        cls.systems = [SQLiteV2(), cls.chain]

    def test_issue_read_transfer_read(self):
        for system in self.systems:
            with self.subTest(system=system.name):
                key = 'P6_' + uuid.uuid4().hex
                system.issue(key, 1000, self.alice)
                self.assertEqual(system.get(key)[2].lower(), self.alice.lower())
                system.transfer(key, self.bob, sender=self.alice)
                self.assertEqual(system.get(key)[2].lower(), self.bob.lower())

    def test_duplicate_issue_rejected(self):
        for system in self.systems:
            with self.subTest(system=system.name):
                key = 'P6_' + uuid.uuid4().hex
                system.issue(key, 1000, self.alice)
                with self.assertRaises(Exception):
                    system.issue(key, 1000, self.alice)

    def test_zero_owner_rejected(self):
        for system in self.systems:
            with self.subTest(system=system.name):
                with self.assertRaises(Exception):
                    system.issue('P6_' + uuid.uuid4().hex, 1000, ZERO_ADDRESS)

    def test_missing_security_rejected(self):
        for system in self.systems:
            with self.subTest(system=system.name):
                with self.assertRaises(Exception):
                    system.get('P6_' + uuid.uuid4().hex)
                with self.assertRaises(Exception):
                    system.transfer('P6_' + uuid.uuid4().hex, self.bob, sender=self.alice)

    def test_unauthorized_transfer_rejected(self):
        for system in self.systems:
            with self.subTest(system=system.name):
                key = 'P6_' + uuid.uuid4().hex
                system.issue(key, 1000, self.alice)
                with self.assertRaises(Exception):
                    system.transfer(key, self.bob, sender=self.other)
                self.assertEqual(system.get(key)[2].lower(), self.alice.lower())

    def test_zero_new_owner_rejected(self):
        for system in self.systems:
            with self.subTest(system=system.name):
                key = 'P6_' + uuid.uuid4().hex
                system.issue(key, 1000, self.alice)
                with self.assertRaises(Exception):
                    system.transfer(key, ZERO_ADDRESS, sender=self.alice)
                self.assertEqual(system.get(key)[2].lower(), self.alice.lower())


if __name__ == '__main__':
    unittest.main()
