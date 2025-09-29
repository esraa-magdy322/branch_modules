from odoo import api, fields, models, _
from odoo.exceptions import UserError


class ExtendAccountAsset(models.Model):
    _inherit = 'account.asset'

    def analytic_account_asset_cron(self):
        assets = self.env['account.asset'].search([])
        for asset in assets:
            # In Odoo 18, we need to check if the asset has an analytic distribution
            # instead of a direct analytic account reference
            if asset.analytic_distribution:
                if len(asset.depreciation_move_ids) > 0:
                    # Pass the entire analytic distribution to move lines
                    analytic_distribution = asset.analytic_distribution
                    for move in asset.depreciation_move_ids:
                        for line in move.line_ids:
                            line.write({'analytic_distribution': analytic_distribution})