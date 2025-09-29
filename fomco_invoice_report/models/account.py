# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
import base64
from io import BytesIO
from odoo.exceptions import UserError
from .num_to_text_ar import amount_to_text_arabic


class ExtendAccountMove(models.Model):
    _inherit = "account.move"

    qr_code_base64 = fields.Char("QR Code", store=True)
    partner_mobile = fields.Char(string='Mobile',
                                 related='partner_id.mobile',
                                 readonly=True,
                                 store=True
                                 )
    is_whatsapp_report = fields.Boolean('Is WHatsapp Report')

    def get_warehouse(self):
        sale = self.env['sale.order'].search(
            [('invoice_ids', '=', self.id)], limit=1)
        location = sale.warehouse_id.name
        if location:
            return location
        else:
            return ""

    def get_so(self):
        sale = self.env['sale.order'].search(
            [('invoice_ids', '=', self.id)], limit=1)
        so = sale.name
        if so:
            return so
        else:
            return "no"

    def get_so_delivery_date(self):
        sale = self.env['sale.order'].search(
            [('invoice_ids', '=', self.id)], limit=1)
        if sale.commitment_date:
            return sale.commitment_date
        else:
            return sale.date_order

    def get_so_type(self):
        sale = self.env['sale.order'].search(
            [('invoice_ids', '=', self.id)], limit=1)
        so = sale.order_type
        if so:
            return so
        else:
            return ""

    def _convert_num_to_text(self, amount):
        return amount_to_text_arabic(abs(amount), 'SAR')

    def generate_qr_code(self):

        def get_qr_encoding(tag, field):
            company_name_byte_array = field.encode('UTF-8')
            company_name_tag_encoding = tag.to_bytes(length=1, byteorder='big')
            company_name_length_encoding = len(
                company_name_byte_array).to_bytes(length=1, byteorder='big')
            return company_name_tag_encoding + company_name_length_encoding + company_name_byte_array

        for record in self:
            qr_code_str = ''


            seller_name_enc = get_qr_encoding(
                1, record.company_id.display_name)
            company_vat_enc = get_qr_encoding(2, record.company_id.vat)
            time_sa = record.invoice_date
            timestamp_enc = get_qr_encoding(3, str(time_sa))
            invoice_total_enc = get_qr_encoding(4, str(record.amount_total))

            total_vat_enc = get_qr_encoding(
                5, str(record.currency_id.round(record.amount_total - record.amount_untaxed)))

            str_to_encode = seller_name_enc + company_vat_enc + \
                timestamp_enc + invoice_total_enc + total_vat_enc
            qr_code_str = base64.b64encode(str_to_encode).decode('UTF-8')
            record.qr_code_base64 = qr_code_str
