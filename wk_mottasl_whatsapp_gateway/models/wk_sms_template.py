# -*- coding: utf-8 -*-
# -*- coding: utf-8 -*-
##############################################################################
# Copyright (c) 2015-Present Webkul Software Pvt. Ltd. (<https://webkul.com/>)
# See LICENSE file for full copyright and licensing details.
# License URL : <https://store.webkul.com/license.html/>
##############################################################################
import requests
import json
import logging
from odoo.tools.rendering_tools import parse_inline_template
from odoo.tools import safe_eval

from urllib3.exceptions import HTTPError

from odoo import _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)


class MottaslWhatsappsTemplate(models.Model):
    _name = 'wk.mottasl.template'
    _description = 'Mottasl template'

    name = fields.Char('Template name')
    language = fields.Char('Template Language')
    active = fields.Boolean('Is template Active')
    description = fields.Char('Template Description')
    variable_count = fields.Integer('Template Variable Count')
    mail_server_id = fields.Many2one('sms.mail.server', string='Mail server')
    template_type = fields.Selection([
        ('template', 'Template'),
        ('richTemplate', 'Rich Template'),
        ('buttonTemplate', 'Button Template'),
    ], string='Template Type', default='template')

    def corn_fatch_template(self):
        mail_servers = self.env['sms.mail.server'].search([('gateway','=','mottasl')])
        for mail_server in mail_servers:
            api_key = mail_server.mottasl_api_key
            headers = {
                        'Content-Type': 'application/json',
                        'apikey': api_key,
                    }
            response = requests.get('https://api.mottasl.com/v2/account/templates', headers=headers,)
            data_list = json.loads(response.text)
            if response:
                data_list = json.loads(response.text)
                for data in data_list:
                    name= data.get('templateId')
                    record = self.env['wk.mottasl.template'].search([('name','=',name),('mail_server_id','=',mail_server.id)])
                    if record:
                        # record.active = data.get('active')
                        record.sudo().write({
                            'active': data.get('active'),
                        })
                        # record.template_type = data.get('templateType')
                    else:
                        values = {
                            'name': data.get('templateId'),
                            'language': data.get('templateLanguage'),
                            'active': data.get('active'),
                            'variable_count': data.get('templateVariableCount'),
                            'description': data.get('templateDesc'),
                            'mail_server_id': mail_server.id,
                            'template_type': data.get('templateType'),
                        }
                        self.sudo().create([values])

    def fetch_templates(self, gateway):

        if gateway and gateway.gateway == 'mottasl':
            api_key = gateway.mottasl_api_key
            headers = {
                        'Content-Type': 'application/json',
                        'apikey': api_key,
                    }
            response = requests.get('https://api.mottasl.com/v2/account/templates', headers=headers,)
            data_list = json.loads(response.text)
            if response:
                data_list = json.loads(response.text)
                for data in data_list:
                    name= data.get('templateId')
                    record = self.env['wk.mottasl.template'].search([('name','=',name),('mail_server_id','=',gateway.id)])
                    if record:
                        # record.active = data.get('active')
                        record.sudo().write({
                            'active': data.get('active'),
                        })
                        # record.template_type = data.get('templateType')
                    else:
                        values = {
                            'name': data.get('templateId'),
                            'language': data.get('templateLanguage'),
                            'active': data.get('active'),
                            'variable_count': data.get('templateVariableCount'),
                            'description': data.get('templateDesc'),
                            'mail_server_id': gateway.id,
                            'template_type': data.get('templateType'),
                        }
                        self.sudo().create([values])


class SmsTemplate(models.Model):
    _inherit = 'wk.sms.template'

    is_whatsapp_template = fields.Boolean(string="Is whatsapp Template")
    whatsapp_template_id = fields.Many2one(comodel_name='wk.mottasl.template', string='Whatsapp Templates')
    template_message = fields.Char(string="Message", related='whatsapp_template_id.description', readonly=True, translate=True)
    mail_server_id = fields.Many2one('sms.mail.server', string='SMS Gateway')
    field_mapping_ids = fields.One2many('wk.fields.mapping', 'sms_template_id', string='Field Mapping')
    whatsapp_temp_var_count = fields.Integer('Variable Count',related='whatsapp_template_id.variable_count')

    @api.onchange("whatsapp_template_id")
    def onchange_whatsapp_template_id(self):
        if self.whatsapp_template_id.variable_count and not self.globally_access:
            if len(self.field_mapping_ids) < self.whatsapp_template_id.variable_count:
                for var in range(len(self.field_mapping_ids),self.whatsapp_template_id.variable_count):
                    self.write(
                        {'field_mapping_ids':[(0,0, {
                                'args':var+1,

                                })]})
        self.sms_body_html = self.whatsapp_template_id.description

    def get_whatsapp_body_data(self, obj, partner_id=None):
        self.ensure_one()
        lang_to_rids = self._get_ids_per_lang(obj.ids)
        all_bodies = {}
        for lang, rids in lang_to_rids.items():
            template = self.with_context(lang=lang)
            # all_bodies.update(template._render_template(template.sms_body_html, self.model, rids))
            template_instructions = parse_inline_template(str(template.sms_body_html))
            variables = self.env['mail.template']._render_eval_context()
            for record in self.env[self.model].browse(rids):
                variables['object'] = record
            results = []
            
            # In Odoo 18, parse_inline_template returns 3 values (literal, expression, default)
            for instruction in template_instructions:
                if len(instruction) >= 2:  # Safely handle different format versions
                    literal, expression = instruction[0], instruction[1]
                    if expression:
                        try:
                            result = safe_eval.safe_eval(expression, variables)
                            if result:
                                results.append(str(result))
                        except Exception as e:
                            results.append(f"Error evaluating {expression}: {e}")
            return results
        # return all_bodies.get(obj.id)

    @api.model
    def send_sms_using_template(self, mob_no, sms_tmpl, sms_gateway=None, obj=None):
        gateway_id = sms_gateway if sms_gateway else super(SmsTemplate, self).send_sms_using_template(mob_no, sms_tmpl, sms_gateway=sms_gateway, obj=obj)
        if gateway_id:
            if gateway_id.gateway == 'mottasl':
                if mob_no and sms_tmpl and gateway_id:
                    args = []
                    ctx = dict(self._context or {})
                    ctx['template'] = sms_tmpl
                    ctx['args_data'] = []
                    smsData = sms_tmpl.get_sms_vals(mob_no, sms_tmpl, gateway_id, obj=obj)
                    smsData.update({'msg': sms_tmpl.with_context(ctx).get_body_data(obj, obj.partner_id) if obj else sms_tmpl.sms_body_html})
                    if obj:
                        args_data = sms_tmpl.with_context(ctx).get_whatsapp_body_data(obj, obj.partner_id)
                        ctx['args_data'] = args_data

                    sms_sms_obj = self.env["wk.sms.sms"].create(smsData)
                    return sms_sms_obj.with_context(ctx).send_sms_via_gateway(
                        sms_sms_obj.msg, [sms_sms_obj.to], from_mob=None, sms_gateway=gateway_id)
                return False

            else:
                gateway_id = super(SmsTemplate, self).send_sms_using_template(mob_no, sms_tmpl, sms_gateway=sms_gateway, obj=obj)
        else:
            _logger.info(
                "----------------------------- SMS Gateway not found ----------\
                ---------------")
        return gateway_id


class WkFieldsMapping(models.Model):
    _name = 'wk.fields.mapping'
    _description = "Wk Field Mapping"

    args = fields.Integer('Argument no.')
    experssion = fields.Char('Experssion')
    sms_template_id = fields.Many2one('wk.sms.template', string='Sms Template')
