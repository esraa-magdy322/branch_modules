from odoo import models, fields


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    def _prepare_invoice_line(self, **optional_values):
        """Prepare the dict of values to create the new invoice line for a sales order line."""
        res = super()._prepare_invoice_line(**optional_values)

        # Check if warehouse has analytic account
        warehouse = self.order_id.warehouse_id
        if warehouse and hasattr(warehouse, 'analytic_account_id') and warehouse.analytic_account_id:
            # For Odoo 18, use the new analytic distribution format
            res['analytic_distribution'] = {
                str(warehouse.analytic_account_id.id): 100.0
            }

        return res