# Permanent Accounting Decision: Weighted Average Cost

**Decision status:** Permanent and mandatory for all future phases.

**Applies to:** Inventory, Purchasing, Sales, Sale Returns, Purchase Returns, COGS, Gross Profit, Reports, database schema, APIs, services, tests, and frontend workflows.

## Required costing policy

The system must use **Weighted Average Cost (WAC)** for inventory costing. The system must not be designed around FIFO, LIFO, or a selectable costing method unless the project instructions are explicitly changed in a future decision.

Each product variant must maintain a weighted average unit cost. When new purchased stock is received for a variant, recalculate the average cost using the existing quantity and average cost together with the received quantity and purchase unit cost:

```text
new_average_unit_cost =
    ((existing_quantity × existing_average_unit_cost)
      + (received_quantity × purchase_unit_cost))
    ÷ (existing_quantity + received_quantity)
```

The implementation must use appropriate decimal arithmetic and rounding rules for PKR monetary values. The exact database precision and rounding policy must be documented in the domain schema/migration.

## Sale cost snapshot requirement

At the time a sale is posted, capture the applicable weighted average unit cost on every `SaleItem` as an immutable cost snapshot. Sale COGS must be calculated from that snapshot:

```text
sale_item_cogs = sale_quantity × sale_item_cost_snapshot
```

Historical sale COGS must never be recalculated from the current product-variant average cost. Future purchases may change the current weighted average cost, but they must not change the cost, COGS, or gross profit already recorded for a posted sale.

## Traceability requirements

Preserve original purchase quantities and purchase unit costs for every purchase item. Purchase records and purchase items are historical source records and must not be overwritten when the current weighted average changes. Stock movements must reference their source business document where appropriate.

The costing design must support auditability from:

```text
Purchase Item(s) → Variant Cost/Stock Update → SaleItem Cost Snapshot → COGS → Gross Profit
```

Weighted average recalculation, sale posting, stock movement creation, and SaleItem cost snapshot creation must be transaction-safe. A sale must not commit if its stock/cost update fails, and a failed transaction must not leave partial inventory, sale, or COGS records.

## Financial rule

```text
Gross Profit = Sales Revenue − COGS
```

Gross profit must be calculated from actual sale revenue and immutable SaleItem cost snapshots. Users must not manually enter or edit gross profit as a source of truth.

## Acceptance tests required

Future implementation phases must include tests proving that:

1. A first purchase establishes the variant weighted average cost.
2. A later purchase recalculates the average using quantity-weighted costs.
3. Original purchase quantities and unit costs remain unchanged and traceable.
4. A sale stores the weighted average unit cost on every SaleItem.
5. A later purchase changes the current average but does not change historical SaleItem cost snapshots, COGS, or gross profit.
6. Sale COGS equals sale quantity multiplied by the SaleItem cost snapshot.
7. Insufficient stock and failed transactions do not create partial sale, movement, or COGS records.
8. No FIFO tables, FIFO allocation algorithm, or FIFO-specific business logic is introduced.

Any proposed change that conflicts with this decision must stop implementation and request an explicit project-instruction change before proceeding.
