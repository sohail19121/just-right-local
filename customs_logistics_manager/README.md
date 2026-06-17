# Customs Logistics Manager

## Overview

`customs_logistics_manager` is an Odoo 19 addon for customs, BOE, gatepass, shipment, and logistics charge operations.

The main business objects are:

- `customs.audit.log` for customs movement tracking
- `local.gatepass.log` for local gatepass issue and movement history
- `boe.log` for bill of entry and bill of exit processing
- `shipment.portal.record` for export and import shipment coordination

The module also includes:

- PDF reports for audits, BOEs, gatepasses, and shipments
- portal shipment pages under `/my/shipments`
- logistics charge synchronization from stock pickings into shipments

## Main Menu Structure

- `Jr Logistics`
- `Customs Operations`
- `Gatepass & Movement`
- `Shipments`
- `Reports`
- `Configuration`

## Operational Flow

1. Create the operational record from BOE, shipment, gatepass, or customs audit.
2. Review linked sale, purchase, transfer, and invoice references.
3. Maintain product lines and logistics charges where applicable.
4. Move the record through its workflow states.
5. Print reports or share shipment updates through the portal when needed.

## Included Models

- `audit.movement.type`
- `boe.type`
- `gatepass.type`
- `customs.audit.log`
- `customs.audit.log.product.line`
- `customs.audit.log.line`
- `boe.log`
- `boe.log.line`
- `local.gatepass.log`
- `local.gatepass.product.line`
- `local.gatepass.line`
- `shipment.portal.record`
- `shipment.portal.product.line`
- `shipment.portal.charge.line`
