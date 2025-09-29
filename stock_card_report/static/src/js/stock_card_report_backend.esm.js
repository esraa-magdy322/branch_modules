/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { Component, onWillStart, useRef, useState } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { useSetupAction } from "@web/search/action_hook";
import { Layout } from "@web/search/layout";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";

/**
 * Stock Card Report Component
 *
 * This component replaces the legacy JS implementation with Odoo 18's Owl framework.
 */
export class StockCardReport extends Component {
    static template = "stock_card_report.ReportTemplate";
    static components = { Layout };
    static props = { ...standardActionServiceProps };

    setup() {
        this.actionService = useService("action");
        this.orm = useService("orm");
        this.rpc = useService("rpc");
        this.contentRef = useRef("content");

        onWillStart(this.onWillStart);
        useSetupAction({
            getLocalState: () => ({
                html: this.state.html,
            }),
        });

        // Initialize state
        this.state = useState({
            html: this.props.state?.html || "",
        });

        // Process context
        const { active_id, active_model, context, ttype, url } = this.props.action.context;
        this.controllerUrl = url;

        this.context = context || {};
        Object.assign(this.context, {
            active_id: active_id || this.props.action.params.active_id,
            model: active_model || false,
            ttype: ttype || false,
        });

        if (this.context.model) {
            this.props.updateActionState({ active_model: this.context.model });
        }
    }

    async onWillStart() {
        if (!this.state.html) {
            const result = await this.rpc(
                "/stock_card_report/report/get_html",
                { context: this.context }
            );
            this.state.html = result.html;
        }
    }

    onClickPrint() {
        this.orm.call(
            "report.stock_card_report.report_stock_card_report_pdf",
            "print_report",
            [this.context.active_id, this.context]
        ).then((result) => {
            this.actionService.doAction(result);
        });
    }

    onClickExport() {
        this.orm.call(
            "report.stock_card_report.report_stock_card_report_pdf",
            "export_report",
            [this.context]
        ).then((result) => {
            this.actionService.doAction(result);
        });
    }
}

// Template is defined in the static/src/components/stock_card_report.xml file

// Register the client action
registry.category("actions").add("stock_card_report_backend", StockCardReport);