# Odoo Portfolio Sample — Saman Navidi

A small, self-contained Odoo module written as a **public portfolio sample**.
It demonstrates, in sanitized form, a pattern from my production ERP work:
investigating inventory discrepancies between Odoo stock records and physical
counts by tracing stock moves and detecting duplicated/failed external syncs.

> Honesty note: this is sample code written for portfolio purposes. It is not
> copied from any employer's codebase. The production incident that inspired
> it (a multi-thousand-device inventory discrepancy traced to duplicated REST
> sync moves) is described in my CV; this module recreates the *method* —
> scheduled integrity checks, duplicate-move detection, and an audit trail —
> so reviewers can judge the code directly.

## What the module does

`stock_integrity_check` adds:

- A scheduled check (daily cron) that compares on-hand quantities
  (`stock.quant`) against the sum of done stock moves per product/location
  and records any mismatch in an integrity log.
- Detection of suspected duplicate moves created by external integrations:
  same product, location pair, quantity and reference within a configurable
  time window.
- An integrity log model (`stock.integrity.log`) with severity, expected vs
  actual quantity, and a one-click link to the suspect moves, so an operator
  can investigate without writing SQL by hand.
- Access rules: inventory managers can run checks and resolve logs; regular
  inventory users can only read them.

## Compatibility

Written against Odoo 17/18 ORM conventions (also compatible with 16 with no
changes). Depends only on `stock`.

## About me

Senior ERP specialist, 10+ years, 350+ projects. Odoo functional + technical
(20+ custom modules in production), Bizagi/Camunda, data analytics
(MSc Data Analytics). Based in Berlin, working in English.
LinkedIn: linkedin.com/in/saman-navidi
