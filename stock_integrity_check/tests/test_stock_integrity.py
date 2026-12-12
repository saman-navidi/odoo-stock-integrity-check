# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase


class TestStockIntegrity(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Check = cls.env["stock.integrity.check"]
        cls.Log = cls.env["stock.integrity.log"]
        cls.product = cls.env["product.product"].create(
            {"name": "Integrity Test Product", "type": "product"}
        )
        cls.stock_location = cls.env.ref("stock.stock_location_stock")
        cls.supplier_location = cls.env.ref("stock.stock_location_suppliers")

    def _make_done_move(self, qty, origin="TEST-SYNC"):
        move = self.env["stock.move"].create(
            {
                "name": "Integrity test move",
                "product_id": cls.product.id,
                "product_uom_qty": qty,
                "product_uom": cls.product.uom_id.id,
                "location_id": cls.supplier_location.id,
                "location_dest_id": cls.stock_location.id,
                "origin": origin,
            }
        )
        move._action_confirm()
        move._action_assign()
        move.quantity = qty
        move._action_done()
        return move

    def test_expected_qty_from_moves(self):
        self._make_done_move(5)
        expected = self.Check._expected_qty_from_moves(
            self.product, self.stock_location
        )
        self.assertEqual(expected, 5)

    def test_duplicate_move_is_flagged(self):
        self._make_done_move(3)
        self._make_done_move(3)
        self.Check.check_duplicate_moves()
        logs = self.Log.search(
            [
                ("check_type", "=", "duplicate_move"),
                ("product_id", "=", self.product.id),
            ]
        )
        self.assertTrue(logs, "Identical sync moves should be flagged")

    def test_log_resolve(self):
        log = self.Log.create(
            {"name": "manual", "check_type": "quant_mismatch"}
        )
        log.action_resolve()
        self.assertEqual(log.state, "resolved")
