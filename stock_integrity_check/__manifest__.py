# -*- coding: utf-8 -*-
{
    "name": "Stock Integrity Check",
    "version": "17.0.1.0.0",
    "summary": "Scheduled inventory integrity checks and duplicate-move detection",
    "author": "Saman Navidi",
    "license": "LGPL-3",
    "category": "Inventory/Inventory",
    "depends": ["stock"],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "data/cron.xml",
    ],
    "installable": True,
    "application": False,
}
