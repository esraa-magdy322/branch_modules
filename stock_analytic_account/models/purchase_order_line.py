from odoo import api, fields, models, _


class ExtendPurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    def _prepare_account_move_line(self, move=False):
        res = super(ExtendPurchaseOrderLine, self)._prepare_account_move_line(move)
        
        # Determine which analytic account to use
        if not self.order_id.picking_type_id.warehouse_id.account_analytic_id:
            # No warehouse analytic account, use the one from the purchase order line
            if self.analytic_distribution:
                # Keep existing distribution
                analytic_distribution = self.analytic_distribution
            else:
                # No analytic distribution set
                analytic_distribution = {}
        else:
            # Use warehouse analytic account
            warehouse_analytic_id = self.order_id.picking_type_id.warehouse_id.account_analytic_id.id
            analytic_distribution = {str(warehouse_analytic_id): 100}
        
        # Update result with the analytic distribution
        res.update({'analytic_distribution': analytic_distribution})
        return res
