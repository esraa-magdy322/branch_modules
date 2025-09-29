from odoo import models, fields, api
from odoo.exceptions import ValidationError

class res_partner_inherit(models.Model):
   _inherit = 'res.partner'

   has_branches = fields.Boolean('Has Branches')

   @api.constrains("vat","has_branches")
   def allowed_tax_dupl_or_not(self):
      for rec in self.sudo():
         if rec.vat and not rec.has_branches and not rec.parent_id.has_branches:
            #confirm that this vat not assigned for another partner in this case
            if self.env['res.partner'].sudo().search([('vat','=',rec.vat),('id',"!=",rec.id)]):
               raise ValidationError(
                  "This tax number isn't allowed for duplication!")






