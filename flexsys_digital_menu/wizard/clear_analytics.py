from datetime import timedelta

from odoo import _, fields, models
from odoo.exceptions import AccessError, UserError


class ClearAnalytics(models.TransientModel):
    _name = 'flexsys.menu.clear.analytics'
    _description = 'Clear Digital Menu Analytics'

    period = fields.Selection([
        ('all', 'All records'), ('30', 'Older than 30 days'),
        ('60', 'Older than 60 days'), ('90', 'Older than 90 days'),
        ('custom', 'Custom period'),
    ], required=True, default='90')
    menu_id = fields.Many2one('flexsys.menu', string='Menu (optional)')
    date_from = fields.Date(string='Start date')
    date_to = fields.Date(string='End date')
    confirmed = fields.Boolean(string='I understand that deletion is permanent')

    def action_clear(self):
        self.ensure_one()
        if not self.env.user.has_group('flexsys_digital_menu.group_digital_menu_manager'):
            raise AccessError(_('Only Digital Menu administrators can clear analytics.'))
        if not self.confirmed:
            raise UserError(_('Please confirm permanent deletion.'))
        domain = [('company_id', 'in', self.env.companies.ids)]
        if self.menu_id:
            if self.menu_id.company_id not in self.env.companies:
                raise AccessError(_('The selected menu is outside your allowed companies.'))
            domain.append(('menu_id', '=', self.menu_id.id))
        if self.period == 'custom':
            if not self.date_from or not self.date_to or self.date_from > self.date_to:
                raise UserError(_('Enter a valid start and end date.'))
            domain.extend([('event_date', '>=', self.date_from), ('event_date', '<=', self.date_to)])
        elif self.period in ('30', '60', '90'):
            domain.append(('event_at', '<', fields.Datetime.now() - timedelta(days=int(self.period))))
        elif self.period != 'all':
            raise UserError(_('Select a valid period.'))
        events = self.env['flexsys.menu.analytics.event'].search(domain)
        count = len(events)
        events.unlink()
        return {'type': 'ir.actions.client', 'tag': 'display_notification', 'params': {
            'title': _('Analytics cleared'), 'message': _('Deleted records: %s', count),
            'type': 'success', 'sticky': False,
            'next': {'type': 'ir.actions.act_window_close'},
        }}
