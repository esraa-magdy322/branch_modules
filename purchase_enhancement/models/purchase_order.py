from odoo import models, fields, _, api
from odoo.exceptions import UserError
import json


class ExtendPurchaseOrderLine(models.Model):
    _inherit = 'purchase.order.line'

    def _prepare_account_move_line(self, move=False):
        res = super()._prepare_account_move_line(move=False)
        res["name"] = self.name
        return res


class ExtendPurchaseOrder(models.Model):
    _inherit = 'purchase.order'

    order_type = fields.Selection(string='Order Type',
                                  selection=[('local', 'Local'),
                                             ('import', 'Import'),
                                             ('internal', 'Internal')])

    p_notes = fields.Text(string="Notes")

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            company_id = vals.get('company_id')
            if company_id and 'order_type' in vals:
                company = self.env['res.company'].sudo().browse(company_id)
                if vals['order_type'] == "local":
                    sequence_id = self.env['ir.sequence'].sudo().search(
                        [('company_id', '=', company.id), ('order_type', '=', "local")], limit=1)
                    if sequence_id:
                        vals['name'] = self.env['ir.sequence'].next_by_code(sequence_id.code)
                elif vals['order_type'] == "import":
                    sequence_id = self.env['ir.sequence'].sudo().search(
                        [('company_id', '=', company.id), ('order_type', '=', "import")], limit=1)
                    if sequence_id:
                        vals['name'] = self.env['ir.sequence'].next_by_code(sequence_id.code)
                elif vals['order_type'] == "internal":
                    sequence_id = self.env['ir.sequence'].sudo().search(
                        [('company_id', '=', company.id), ('order_type', '=', "internal")], limit=1)
                    if sequence_id:
                        vals['name'] = self.env['ir.sequence'].next_by_code(sequence_id.code)

        result = super(ExtendPurchaseOrder, self).create(vals_list)
        return result

    def _prepare_invoice(self):
        """Prepare the dict of values to create the new invoice for a purchase order.
        """
        self.ensure_one()
        move_type = self._context.get('default_move_type', 'in_invoice')

        journal_id = self.env['account.journal'].search([('order_type', '=', self.order_type)], limit=1)

        # journal = self.env['account.move'].with_context(default_move_type=move_type)._get_default_journal()
        # if not journal:
        #     raise UserError(_('Please define an accounting purchase journal for the company %s (%s).') % (
        #     self.company_id.name, self.company_id.id))
        if not journal_id:
            raise UserError(_('Please define an accounting purchase journal for the type %s.') % self.order_type)
        partner_invoice = self.env['res.partner'].browse(self.partner_id.address_get(['invoice'])['invoice'])
        partner_bank_id = self.partner_id.commercial_partner_id.bank_ids.filtered_domain(['|', ('company_id', '=', False), ('company_id', '=', self.company_id.id)])[:1]

        # partner_invoice_id = self.partner_id.address_get(['invoice'])['invoice']
        # partner_bank_id = self.partner_id.commercial_partner_id.bank_ids.filtered_domain(
        #     ['|', ('company_id', '=', False), ('company_id', '=', self.company_id.id)])[:1]
        invoice_vals = {
            'ref': self.partner_ref or '',
            'journal_id': journal_id.id,
            'move_type': move_type,
            'narration': self.notes,
            'currency_id': self.currency_id.id,
            'invoice_user_id': self.user_id and self.user_id.id or self.env.user.id,
            'partner_id': partner_invoice.id,
            'fiscal_position_id': (
                        self.fiscal_position_id or self.fiscal_position_id._get_fiscal_position(partner_invoice)).id,
            'payment_reference': self.partner_ref or '',
            'partner_bank_id': partner_bank_id.id,
            'invoice_origin': self.name,
            'invoice_payment_term_id': self.payment_term_id.id,
            'invoice_line_ids': [],
            'company_id': self.company_id.id,
            'purchase_order_type': self.order_type,
            'purchase_order_id': self.id,
        }
        return invoice_vals


class IRSequenceInherit(models.Model):
    _inherit = 'ir.sequence'

    order_type = fields.Selection(string='Order Type',
                                  selection=[('local', 'Local'),
                                             ('import', 'Import'),
                                             ('internal', 'Internal')])
