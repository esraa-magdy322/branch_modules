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



class SmsMailServer(models.Model):
    """Configure the mottasl sms gateway."""

    _inherit = "sms.mail.server"
    _name = "sms.mail.server"
    _description = "Mottasl Gateway"

    mottasl_api_key = fields.Char(string="Mottasl Api Key")

    def test_conn_mottasl(self):
        fetch_templates = self.env['wk.mottasl.template'].fetch_templates(self)
        test_template = self.env['wk.mottasl.template'].search([('variable_count','=',0)], limit=1)
        mobile_number = self.user_mobile_no
        response = self.env['wk.sms.sms'].send_sms_using_mottasl(
            test_template, mobile_number, sms_gateway=self)
        if response and response.get(mobile_number) and response[mobile_number].get('messageId'):
            msg_status = self.env['wk.sms.sms'].get_sms_status_for_mottasl(self,response[mobile_number].get('messageId'))
            if msg_status in ['delivered','sent','seen']:
                if self.sms_debug:
                    _logger.info(
                        "===========Test Connection status has been sent on %r \
                        mobile number", mobile_number)
                raise UserError(
                    "Test Connection status has been sent on %s mobile \
                    number" % mobile_number)

        else:
            if self.sms_debug:
                _logger.error(
                    "==========One of the information given by you is wrong. \
                    It may be [Mobile Number] or [Token]")
            raise UserError(
                "One of the information given by you is wrong. It may be \
                [Mobile Number] or [Token]")

    def fetch_temp_mottasl(self):
        if self.mottasl_api_key:
            self.env['wk.mottasl.template'].fetch_templates(self)
        else:
            raise UserError('Please give Mottasl Api key before fetching templates')

    @api.model
    def get_reference_type(self):
        selection = super(SmsMailServer, self).get_reference_type()
        selection.append(('mottasl', 'Mottasl'))
        return selection


class SmsBase(models.AbstractModel):
    _inherit = "sms.base.abstract"

    def send_sms_using_mottasl(self,template_id, mob_no, from_mob=None, sms_gateway=None):

        if not sms_gateway or not template_id or not mob_no:
            return {}
        if sms_gateway.gateway == "mottasl":
            apikey = sms_gateway.mottasl_api_key
            try:
                if apikey:
                    response_dict = {}
                    for mobi_no in mob_no.split(','):
                        headers = {
                                    'Content-Type': 'application/json',
                                    'apikey': apikey,
                                }
                        json_data = {
                                    'channel': 'whatsapp',
                                    'recipient': mobi_no,
                                    'type': template_id.template_type,
                                    'templateLanguage': template_id.language,
                                    'templateId':template_id.name,
                                }
                        if self._context.get('args_data'):
                            json_data['templateArgs'] = self._context.get('args_data')
                        res = requests.post('https://api.mottasl.com/v2/message', headers=headers, json=json_data)
                        if res.status_code == 200:
                            response_dict.update(
                                {mobi_no: json.loads(res.text)})
                    return response_dict
            except HTTPError as e:
                logging.info(
                    '---------------Mottasl HTTPError--------------\
                    --------', exc_info=True)
                _logger.info(
                    "---------------Mottasl HTTPError While Sending SMS ----%r---\
                    ------", e)
                return {}
            except Exception as e:
                logging.info(
                    '---------------Mottasl Exception While Sending SMS -----\
                    -----', exc_info=True)
                _logger.info(
                    "---------------Mottasl Exception While Sending SMS -----%r----\
                    -----", e)
                return {}
        return {}


    def get_sms_status_for_mottasl(self,sms_gateway, mottasl_sms_id):
        if not mottasl_sms_id:
            return {}
        if mottasl_sms_id:
            try:
                # Message sms_id for which the details have to be retrieved
                apikey = sms_gateway.mottasl_api_key
                headers = {
                                    'Content-Type': 'application/json',
                                    'apikey': apikey,
                                }
                response_history = requests.get(f'https://api.mottasl.com/v2/message/{mottasl_sms_id}', headers=headers)
                data_list = json.loads(response_history.text)
                return {'status': data_list.get('deliveryStatus'),
                        'body': data_list.get('text')}
            except HTTPError as e:
                logging.info(
                    '---------------Netelip HTTPError-----------------\
                    -----', exc_info=True)
                _logger.info(
                    "---------------Netelip HTTPError For SMS History----%r------\
                    ---", e)
                return {}
            except Exception as e:
                logging.info(
                    '---------------Netelip Exception While Sending SMS --------\
                    --', exc_info=True)
                _logger.info(
                    "---------------Netelip Exception For SMS History-----%r-----\
                    ----", e)
                return {}
        return {}


class WkSmsInherit(models.Model):
    _inherit = 'wk.sms.sms'


    def send_sms_via_gateway(self, body_sms, mob_no, from_mob=None, sms_gateway=None):
        self.ensure_one()
        gateway_id = sms_gateway if sms_gateway else super(
            WkSmsInherit, self).send_sms_via_gateway(
            body_sms, mob_no, from_mob=from_mob, sms_gateway=sms_gateway)
        if gateway_id:
            if gateway_id.gateway == 'mottasl':
                for element in mob_no:
                    for mobi_no in element.split(','):
                        ctx = dict(self._context or {})
                        if self.template_id:
                            template = self.template_id
                        else:
                            template = self._context.get('template')
                        if template:
                            whatsapp_template = template.whatsapp_template_id
                        else:
                            whatsapp_template = False
                        response = self.with_context(ctx).send_sms_using_mottasl(
                            whatsapp_template, mobi_no, from_mob=from_mob,
                            sms_gateway=gateway_id)

                        if response:
                            for key in response.keys():

                                if key == mobi_no:
                                    if self._context.get('args_data'):
                                        template_args = ','.join(self._context.get('args_data'))
                                    else:
                                        template_args = ''
                                    sms_report_obj = self.env["sms.report"].create(
                                        {
                                            'to': mobi_no, 'msg':body_sms,
                                            'sms_sms_id': self.id,
                                            "auto_delete": self.auto_delete,
                                            'sms_gateway_config_id': gateway_id.id,
                                            'template_id':template.id,
                                            'template_args': template_args})
                                    vals = {'state':'undelivered'}
                                    if response[mobi_no].get('messageId'):
                                        messageId = response[mobi_no].get('messageId')
                                        vals['mottasl_sms_id'] = messageId
                                        # Get SMS status
                                        msg_status_dict = self.get_sms_status_for_mottasl(sms_report_obj.sms_gateway_config_id, messageId)
                                        vals['msg'] = msg_status_dict.get('body')
                                        msg_status = msg_status_dict.get('status')
                                        if msg_status in ['sent','accepted']:
                                            vals['state'] = 'sent'
                                        elif msg_status == 'failed':
                                            vals['state'] = 'failed'
                                        elif msg_status in ['delivered','seen']:
                                            if sms_report_obj.auto_delete:
                                                sms_report_obj.unlink()
                                            else:
                                                vals['state'] = 'delivered'
                                    if sms_report_obj:
                                        sms_report_obj.write(vals)
                                else:
                                    self.write({'state': 'error'})
                        else:
                            self.write({'state': 'error'})
                else:
                    self.write({'state': 'sent'})
            else:
                gateway_id = super(WkSmsInherit, self).send_sms_via_gateway(
                    body_sms, mob_no, from_mob=from_mob,
                    sms_gateway=sms_gateway)
        else:
            _logger.info(
                "----------------------------- SMS Gateway not found ----------\
                ---------------")
        return gateway_id


class SmsReport(models.Model):
    """SMS report."""

    _inherit = "sms.report"

    mottasl_sms_id = fields.Char("Mottasl SMS ID")
    template_id = fields.Many2one('wk.sms.template', string="Template")
    template_args = fields.Char('Template Arguments')

    @api.onchange("template_id")
    def onchange_template_id(self):
        self.msg = self.template_id.whatsapp_template_id.description

    @api.model
    def cron_function_for_sms(self):
        _logger.info(
            "************** Cron Function For Mottasl SMS Send****************")
        sms_reports = self.search([('state', 'in', ['new','undelivered','failed']),('sms_gateway_config_id.gateway','=', 'mottasl')], limit=10000)
        if sms_reports:
            sms_reports.send_now()
            self._cr.commit()
        return super(SmsReport, self).cron_function_for_sms()

    @api.model
    def sms_delivery_cron(self):
        _logger.info(
            "************** Cron Function For Mottasl Delivery SMS *******************")
        all_sms_report = self.search([('state', 'in', ('sent', 'new','delivered')),('sms_gateway','=','mottasl'),('mottasl_sms_id','!=',False)])
        for sms in all_sms_report:
            sms_sms_obj = sms.sms_sms_id
            if sms.mottasl_sms_id:
                msg_status_dict = self.get_sms_status_for_mottasl(sms.sms_gateway_config_id, sms.mottasl_sms_id)
                msg_status = msg_status_dict.get('status')
                if msg_status in ['sent','accepted']:
                    sms.write(
                        {'state': 'sent',
                            "status_hit_count": sms.status_hit_count + 1})
                elif msg_status == 'failed':
                    sms.write(
                        {'state': 'failed',
                            "status_hit_count": sms.status_hit_count + 1})
                elif msg_status in ['delivered','seen']:
                    if sms.auto_delete:
                        sms.unlink()
                        if sms_sms_obj.auto_delete and not \
                           sms_sms_obj.sms_report_ids:
                            sms_sms_obj.unlink()
                    else:
                        sms.write(
                            {'state': 'delivered',
                                "status_hit_count": sms.status_hit_count + 1})
                else:
                    sms.write({'state': 'undelivered',
                               "status_hit_count": sms.status_hit_count + 1})
            else:
                sms.send_now()
        super(SmsReport, self).sms_delivery_cron()
        return True


    def send_sms_via_gateway(self, body_sms, mob_no, from_mob=None, sms_gateway=None):
        self.ensure_one()
        gateway_id = sms_gateway if sms_gateway else super(
            SmsReport, self).send_sms_via_gateway(
            body_sms, mob_no, from_mob=from_mob, sms_gateway=sms_gateway)
        if gateway_id:
            if gateway_id.gateway == 'mottasl':
                if mob_no:
                    for element in mob_no:
                        count = 1
                        for mobi_no in element.split(','):
                            if count == 1:
                                self.to = mobi_no
                                rec = self
                            else:
                                rec = self.create({
                                    'to': mobi_no, 'msg': body_sms,
                                    "auto_delete": self.auto_delete,
                                    'sms_gateway_config_id': gateway_id.id,
                                    'template_id':self.template_id.id,
                                    'template_args': self.template_args})
                            whatsapp_template = self.template_id.whatsapp_template_id
                            ctx = dict(self._context or {})
                            if self.template_args:
                                template_args = (self.template_args).split(',')
                            else:
                                template_args=[]
                            ctx['args_data']=template_args
                            response = self.with_context(ctx).send_sms_using_mottasl(
                                whatsapp_template, mobi_no, from_mob=from_mob,
                                sms_gateway=gateway_id)
                            for key in response.keys():
                                if key == mobi_no:
                                    vals = {'state':'undelivered'}
                                    if response[mobi_no].get('messageId'):
                                        messageId = response[mobi_no].get('messageId')
                                        vals['mottasl_sms_id'] = messageId
                                        msg_status_dict = self.get_sms_status_for_mottasl(rec.sms_gateway_config_id, messageId)
                                        vals['msg'] = msg_status_dict.get('body')
                                        msg_status = msg_status_dict.get('status')
                                        if msg_status in ['sent','accepted']:
                                            vals['state'] = 'sent'
                                        elif msg_status == 'failed':
                                            vals['state'] = 'failed'
                                        elif msg_status in ['delivered','seen']:
                                            if rec.auto_delete:
                                                rec.unlink()
                                            else:
                                                vals['state'] = 'delivered'
                                    if rec:
                                        rec.write(vals)
                            count += 1
                else:
                    self.write({'state': 'sent'})
            else:
                gateway_id = super(SmsReport, self).send_sms_via_gateway(
                    body_sms, mob_no, from_mob=from_mob,
                    sms_gateway=sms_gateway)
        return gateway_id


class AccountMove(models.Model):
    _inherit = 'account.move'

    def get_record_url(self):
        self.ensure_one()
        self.get_portal_url(report_type='pdf', download=True)
        url = self.get_base_url() + '/my/file/download/%s?model=account.move&report_ref=account.account_invoices&access_token=%s&report_type=pdf&download=true'%(self.id, self.access_token)
        return url

    def action_send_message_manual(self):
        view = self.env.ref('wk_mottasl_whatsapp_gateway.send_manual_message_form_view')
        return {
            'name': _('Send Message'),
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'manual.message.wizard',
            'views': [(view.id, 'form')],
            'view_id': view.id,
            'target': 'new',
        }

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def get_record_url(self):
        self.ensure_one()
        self.get_portal_url(report_type='pdf', download=True)
        url = self.get_base_url() + '/my/file/download/%s?model=sale.order&report_ref=sale.action_report_saleorder&access_token=%s&report_type=pdf&download=true'%(self.id, self.access_token)
        return url

    def action_send_message_manual(self):
        view = self.env.ref('wk_mottasl_whatsapp_gateway.send_manual_message_form_view')
        return {
            'name': _('Send Message'),
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'manual.message.wizard',
            'views': [(view.id, 'form')],
            'view_id': view.id,
            'target': 'new',
        }

class StockPicking(models.Model):
    _inherit = 'stock.picking'

    def get_record_url(self):
        self.ensure_one()
        access_token = self.sale_id.access_token
        url = self.get_base_url() + '/my/file/download/%s?model=stock.picking&report_ref=stock.action_report_delivery&access_token=%s&report_type=pdf&download=true'%(self.id, access_token)
        return url

    def _get_report_base_filename(self):
        self.ensure_one()
        return f'{self.name}'

    def action_send_message_manual(self):
        view = self.env.ref('wk_mottasl_whatsapp_gateway.send_manual_message_form_view')
        return {
            'name': _('Send Message'),
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'manual.message.wizard',
            'views': [(view.id, 'form')],
            'view_id': view.id,
            'target': 'new',
        }
