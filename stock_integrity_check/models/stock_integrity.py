# -*- coding: utf-8 -*-
"""Inventory integrity checks.

Two checks, both designed to be safe to run on a live database:

1. ``check_quant_vs_moves`` compares, per product and internal location, the
   on-hand quantity stored in ``stock.quant`` with the quantity implied by
   done stock moves (incoming done moves minus outgoing done moves). Any
   difference beyond a small float tolerance is written to the integrity log.

2. ``check_duplicate_moves`` looks for done moves that share product, source,
   destination, quantity and origin reference within a short time window —
   the classic fingerprint of a retried external sync (REST/webhook) that
   created the same movement twice.
"""
import logging
from datetime import timedelta

from odoo import api, fields, models
from odoo.tools import float_compare

_logger = logging.getLogger(__name__)

QTY_TOLERANCE = 0.001
DUPLICATE_WINDOW_MINUTES = 10


class StockIntegrityLog(models.Model):
    _name = "stock.integrity.log"
    _description = "Stock Integrity Log"
    _order = "create_date desc"

    name = fields.Char(required=True)
    check_type = fields.Selection(
        [
            ("quant_mismatch", "Quant vs Moves Mismatch"),
            ("duplicate_move", "Suspected Duplicate Move"),
        ],
        required=True,
    )
    severity = fields.Selection(
        [("info", "Info"), ("warning", "Warning"), ("error", "Error")],
        default="warning",
        required=True,
    )
    product_id = fields.Many2one("product.product", string="Product")
    location_id = fields.Many2one("stock.location", string="Location")
    expected_qty = fields.Float(string="Expected Quantity (from moves)")
    actual_qty = fields.Float(string="Actual Quantity (on hand)")
    move_ids = fields.Many2many("stock.move", string="Suspect Moves")
    state = fields.Selection(
        [("open", "Open"), ("resolved", "Resolved"), ("ignored", "Ignored")],
        default="open",
        required=True,
    )
    note = fields.Text()

    def action_resolve(self):
        self.write({"state": "resolved"})

    def action_ignore(self):
        self.write({"state": "ignored"})


class StockIntegrityCheck(models.Model):
    _name = "stock.integrity.check"
    _description = "Stock Integrity Check Runner"

    @api.model
    def _expected_qty_from_moves(self, product, location):
        """Quantity implied by done moves for one product/location pair."""
        Move = self.env["stock.move"]
        incoming = Move.search(
            [
                ("product_id", "=", product.id),
                ("location_dest_id", "=", location.id),
                ("state", "=", "done"),
            ]
        )
        outgoing = Move.search(
            [
                ("product_id", "=", product.id),
                ("location_id", "=", location.id),
                ("state", "=", "done"),
            ]
        )
        return sum(incoming.mapped("quantity")) - sum(outgoing.mapped("quantity"))

    @api.model
    def check_quant_vs_moves(self):
        """Compare stock.quant on-hand quantities with move-implied ones."""
        Log = self.env["stock.integrity.log"]
        quants = self.env["stock.quant"].search(
            [("location_id.usage", "=", "internal")]
        )
        created = Log.browse()
        for quant in quants:
            expected = self._expected_qty_from_moves(
                quant.product_id, quant.location_id
            )
            if float_compare(quant.quantity, expected, precision_digits=3) != 0:
                diff = quant.quantity - expected
                if abs(diff) <= QTY_TOLERANCE:
                    continue
                created |= Log.create(
                    {
                        "name": "Quant mismatch: %s @ %s (diff %.3f)"
                        % (quant.product_id.display_name,
                           quant.location_id.display_name, diff),
                        "check_type": "quant_mismatch",
                        "severity": "error" if abs(diff) >= 1 else "warning",
                        "product_id": quant.product_id.id,
                        "location_id": quant.location_id.id,
                        "expected_qty": expected,
                        "actual_qty": quant.quantity,
                        "note": "On-hand quantity does not match done moves. "
                                "Check for duplicate or missing integration moves.",
                    }
                )
        _logger.info("Stock integrity: %s quant mismatches logged", len(created))
        return created

    @api.model
    def check_duplicate_moves(self, window_minutes=DUPLICATE_WINDOW_MINUTES):
        """Flag done moves that look like retried external syncs."""
        Log = self.env["stock.integrity.log"]
        since = fields.Datetime.now() - timedelta(days=7)
        moves = self.env["stock.move"].search(
            [("state", "=", "done"), ("date", ">=", since)],
            order="product_id, location_id, location_dest_id, date",
        )
        created = Log.browse()
        seen = {}
        for move in moves:
            key = (
                move.product_id.id,
                move.location_id.id,
                move.location_dest_id.id,
                round(move.quantity, 3),
                move.origin or "",
            )
            previous = seen.get(key)
            if previous and move.date and previous.date:
                delta = abs((move.date - previous.date).total_seconds()) / 60.0
                if delta <= window_minutes:
                    created |= Log.create(
                        {
                            "name": "Possible duplicate move: %s (%.3f units, %.0f min apart)"
                            % (move.product_id.display_name, move.quantity, delta),
                            "check_type": "duplicate_move",
                            "severity": "warning",
                            "product_id": move.product_id.id,
                            "location_id": move.location_dest_id.id,
                            "move_ids": [(6, 0, [previous.id, move.id])],
                            "note": "Two done moves share product, locations, "
                                    "quantity and origin inside the duplicate "
                                    "window. Typical cause: a retried REST sync.",
                        }
                    )
            seen[key] = move
        _logger.info("Stock integrity: %s duplicate-move suspects logged", len(created))
        return created

    @api.model
    def run_all_checks(self):
        """Entry point for the daily cron."""
        self.check_quant_vs_moves()
        self.check_duplicate_moves()
        return True
