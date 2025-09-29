
import logging
import threading

from odoo import api, fields, models, tools
from odoo.addons.sms.models.sms_sms import SmsSms as OriginalSmsSms


_logger = logging.getLogger(__name__)


class SmsSms(models.Model):
	_inherit = 'sms.sms'

	def _send(self, delete_all=False, raise_exception=False):
		""" This method tries to send SMS after checking the number (presence and
			  formatting). """
		iap_data = [{
			'res_id': record.id,
			'number': record.number,
			'content': record.body,
		} for record in self]

		try:
			iap_results = self.env['sms.api']._send_sms_batch(iap_data)
		except Exception as e:
			_logger.info('Sent batch %s SMS: %s: failed with exception %s', len(self.ids), self.ids, e)
			if raise_exception:
				raise
			self._postprocess_iap_sent_sms([{'res_id': sms.id, 'state': 'server_error'} for sms in self],
										   delete_all=delete_all)
		else:
			_logger.info('Send batch %s SMS: %s: gave %s', len(self.ids), self.ids, iap_results)
			self._postprocess_iap_sent_sms(iap_results, delete_all=delete_all)
		for rec in iap_data:
			message =self.env['sms.sms'].browse(rec['res_id'])
			gateway = self.env['gateway_setup'].search([('active', '=', True)], limit=1)
			mobile_no = message.number
			my_model = 'sms.sms'
			body = message.body
			if gateway:
				response = gateway.send_sms_link(body, mobile_no, gateway.id, my_model, gateway)
				response=eval(response)
				if response['code']=='ok':
					# message.write({'state':'sent'})
					message.write({'state':'sent','error_code':''})
					traces = self.env['mailing.trace'].sudo().search([
					('sms_sms_id_int', 'in', [message.id])
					])
					if traces and message.state=='sent':
						traces.write({'sent': fields.Datetime.now(), 'exception': False,'failure_type': ''})




	OriginalSmsSms._send = _send

