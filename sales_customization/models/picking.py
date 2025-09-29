from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class Picking(models.Model):
    _inherit = 'stock.picking'

    @api.constrains('commitment_date')
    def _check_scheduled_date_day(self):
        for rec in self:
            if rec.scheduled_date and rec.scheduled_date.weekday() == 4:
                raise ValidationError(_("Sorry, select friday on scheduled date is not supported"))
