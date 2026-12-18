# UI functionality audit

This audit accompanies the visual refresh and records which screens are real
workflows versus visual placeholders.

The shared application stylesheet now applies the modern workspace theme to all
module windows, dialogs, tables, forms, tabs, and input controls. Individual
screens can still add their own accent cards without falling back to the old
flat table/button treatment.

## Reviewed in this pass

| Screen | Visual status | Functional status |
| --- | --- | --- |
| Dashboard | Refreshed to the current navy/blue gradient and card theme | Functional: live sales, transaction, inventory, activity, sync and sync-details actions |
| Products | Refreshed table spacing, readable actions and catalogue header | Functional: search, category filter, refresh, add product, category, unit, edit details, set price, deactivate, pagination |
| Inventory | Refreshed KPI cards, section cards, tables and refresh action | Partially functional: metrics and low-stock table work; recent stock movements currently has an explicit TODO and remains empty |

## Existing screens to review next

| Screen | Current status | Next work |
| --- | --- | --- |
| Suppliers | Operational module exists | Apply the new visual system and verify CRUD/payment workflows |
| Orders | Purchase-order module exists | Apply the new visual system and verify receiving/status transitions |
| POS Terminal | Operational sales workflow | Apply the new visual system and verify quantity, pricing, stock and payment states |
| Sales History / My Sales | Operational history and reprint workflow | Apply the new visual system and verify sync/reprint states |
| Customers | Operational module exists | Apply the new visual system and verify ledger/credit behavior |
| Finance | Operational module exists | Apply the new visual system and verify expenses, liabilities and supplier balances |
| Reports | Operational report window exists | Apply the new visual system and verify exports and date filters |
| Users | Operational user-management window exists | Apply the new visual system and verify role/permission editing |
| Settings | Placeholder page in the main shell | Implement actual application settings before release |

During the audit, the Orders and Suppliers screens were found to have a
PyQt/PySide signal compatibility error (`pyqtSignal` imported from PySide6).
Both have been corrected to use PySide6's `Signal`, so the modules can now load
with the rest of the app.

## Known functional gap

`InventoryDashboard.populate_movements_table()` currently clears the table and
contains a TODO to connect a recent-movements repository query. This should be
implemented before the inventory screen is considered complete.
