/** @odoo-module **/

import { formatDateTime } from "@web/core/l10n/dates";
import { localization } from "@web/core/l10n/localization";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { usePopover } from "@web/core/popover/popover_hook";
import { Component, onWillRender } from "@odoo/owl";
import { standardWidgetProps } from "@web/views/widgets/standard_widget_props";

export class QtyForcastPopover extends Component {
    static template = "sale_forcast.QtyDetailPopOver";
    static props = {
        record: Object,
        calcData: Object,
        close: Function,
    };
    setup() {
        this.actionService = useService("action");
    }

    openForecast() {
        this.actionService.doAction({
            type: 'ir.actions.act_window',
            name: 'Forecast',
            res_model: 'product.product',
            views: [[false, 'graph'], [false, 'form']],
            view_mode: 'graph,form',
            context: {
                active_model: 'product.product',
                active_id: this.props.record.data.product_id[0],
                warehouse_id: this.props.record.data.warehouse_id && this.props.record.data.warehouse_id[0],
                move_to_match_ids: this.props.record.data.move_ids.records.map(record => record.resId),
                sale_line_to_match_id: this.props.record.resId,
            }
        });
    }
}

export class QtyForcastWidget extends Component {
    static components = { Popover: QtyForcastPopover };
    static template = "sale_forcast.qtyAtDate";
    static props = {...standardWidgetProps};
    
    setup() {
        this.popover = usePopover(this.constructor.components.Popover, { position: "top" });
        this.calcData = {};
        onWillRender(() => {
            this.initCalcData();
        });
    }

    initCalcData() {
        // calculate data not in record
        const { data } = this.props.record;
        if (data.scheduled_date) {
            // Process data for widget display
            if (data.state === 'sale') {
                this.calcData.will_be_fulfilled = data.free_stock_qty_forcast >= data.qty_to_deliver;
                this.calcData.on_hand_qty_forcast = data.on_hand_qty_forcast;
            } else {
                this.calcData.will_be_fulfilled = data.free_stock_qty_forcast >= data.qty_to_deliver;
                this.calcData.on_hand_qty_forcast = data.on_hand_qty_forcast;
            }
            this.calcData.will_be_late = data.forecast_expected_date && data.forecast_expected_date > data.scheduled_date;
            if (['draft', 'sent'].includes(data.state)) {
                // Moves aren't created yet, then the forecasted is only based on virtual_available of quant
                this.calcData.forecasted_issue = !this.calcData.will_be_fulfilled && !data.is_mto;
            } else {
                // Moves are created, using the forecasted data of related moves
                this.calcData.forecasted_issue = !this.calcData.will_be_fulfilled || this.calcData.will_be_late;
            }
        }
    }

    updateCalcData() {
        // popup specific data
        const { data } = this.props.record;
        if (!data.scheduled_date) {
            return;
        }
        this.calcData.delivery_date = formatDateTime(data.scheduled_date, { format: localization.dateFormat });
        this.calcData.free_stock_qty_forcast = data.free_stock_qty_forcast;
        this.calcData.on_hand_qty_forcast = data.on_hand_qty_forcast;
        if (data.forecast_expected_date) {
            this.calcData.forecast_expected_date_str = formatDateTime(data.forecast_expected_date, { format: localization.dateFormat });
        }
    }

    showPopup(ev) {
        this.updateCalcData();
        this.popover.open(ev.currentTarget, {
            record: this.props.record,
            calcData: this.calcData,
        });
    }
}

export const qtyForcastWidget = {
    component: QtyForcastWidget,
};

registry.category("view_widgets").add("qty_forcast_widget", qtyForcastWidget);
