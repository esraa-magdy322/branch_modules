/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, useState, useRef, onMounted, onWillUnmount } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";

// Import standard Odoo Chart component
import { loadJS } from "@web/core/assets";


export class SmsDashboard extends Component {
    static props = {
        action: { type: Object, optional: true },
        actionId: { type: Number, optional: true },
        className: { type: String, optional: true },
        updateActionState: { type: Function, optional: true },
        globalState: { type: Object, optional: true },
        // Include any other props that might be passed to a client action
        // Keep these as optional to maintain backward compatibility
    };
    static template = "sms_notification.dashboard";
    
    setup() {
        this.actionService = useService("action");
        this.orm = useService("orm");
        
        // References for charts
        this.lineChartRef = useRef("lineChart");
        this.pieChartRef = useRef("pieChart");
        
        // Chart instances
        this.lineChart = null;
        this.pieChart = null;
        
        // Chart data options
        this.lineChartDays = 7;
        this.lineChartType = "all";
        this.pieChartType = "all";
        
        this.state = useState({
            total: 0,
            sent: 0,
            delivered: 0,
            undelivered: 0,
            failed: 0,
            connected: 0,
            gateways: [],
            lineChartData: {
                labels: [],
                datasets: []
            },
            pieChartData: {
                labels: [],
                datasets: []
            }
        });
        
        onMounted(() => this.initializeCharts());
        onWillUnmount(() => this.destroyCharts());
        
        this.loadData();
    }
    
    async initializeCharts() {
        try {
            // Use Odoo's loadJS to load Chart.js from a CDN
            await loadJS("https://cdnjs.cloudflare.com/ajax/libs/Chart.js/3.9.1/chart.min.js");
            
            // Now Chart.js is available as a global object
            if (window.Chart) {
                this.initLineChart();
                this.initPieChart();
            } else {
                console.error("Chart.js was loaded but the global Chart object is not available");
            }
        } catch (error) {
            console.error("Failed to load Chart.js:", error);
        }
    }
    
    initLineChart() {
        if (this.lineChart) {
            this.lineChart.destroy();
        }
        
        const ctx = this.lineChartRef.el.getContext("2d");
        this.lineChart = new window.Chart(ctx, {
            type: "line",
            data: this.state.lineChartData,
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: "top"
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            precision: 0
                        }
                    }
                }
            }
        });
    }
    
    initPieChart() {
        if (this.pieChart) {
            this.pieChart.destroy();
        }
        
        const ctx = this.pieChartRef.el.getContext("2d");
        this.pieChart = new window.Chart(ctx, {
            type: "doughnut",
            data: this.state.pieChartData,
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        position: "right"
                    }
                }
            }
        });
    }
    
    destroyCharts() {
        if (this.lineChart) {
            this.lineChart.destroy();
            this.lineChart = null;
        }
        
        if (this.pieChart) {
            this.pieChart.destroy();
            this.pieChart = null;
        }
    }
    
    updateCharts() {
        if (this.lineChart) {
            this.lineChart.data = this.state.lineChartData;
            this.lineChart.update();
        }
        
        if (this.pieChart) {
            this.pieChart.data = this.state.pieChartData;
            this.pieChart.update();
        }
    }
    
    async loadData() {
        try {
            // Call the controller endpoint instead of a model method
            const result = await this.env.services.rpc({
                route: '/sms_notification/dashboard_data',
                params: { 
                    line_stage: this.lineChartType, 
                    pie_stage: this.pieChartType, 
                    days: this.lineChartDays 
                }
            });
            
            // Update the dashboard data
            this.state.total = result.total_count || 0;
            this.state.sent = result.sent_count || 0; 
            this.state.delivered = result.delivered_count || 0;
            this.state.undelivered = result.undelivered_count || 0;
            this.state.failed = result.failed_count || 0;
            this.state.connected = result.connected_count || 0;
            
            // Update gateway data
            this.state.gateways = [];
            if (result.gateway_data) {
                for (const [key, value] of Object.entries(result.gateway_data)) {
                    this.state.gateways.push({
                        id: key,
                        name: key,
                        total: value.total_count || 0,
                        sent: value.sent_count || 0,
                        delivered: value.delivered_count || 0,
                        undelivered: value.undelivered_count || 0,
                        failed: value.failed_count || 0
                    });
                }
            }
            
            // Update line chart data
            if (result.line_data && result.line_data.labels) {
                // Extract the data from the complex structure
                const lineLabels = result.line_data.labels || [];
                
                // The data structure returned by controller is complex, extract values
                let lineDataValues = [];
                if (result.line_data.data && result.line_data.data.length) {
                    // Extract count values from each data point
                    lineDataValues = result.line_data.data.map(dataPoint => {
                        // If count is an array, extract the correct index
                        if (dataPoint.count && Array.isArray(dataPoint.count)) {
                            // Find the first non-zero value in the array
                            const value = dataPoint.count.find(c => c > 0) || 0;
                            return value;
                        }
                        return 0;
                    });
                }
                
                this.state.lineChartData = {
                    labels: lineLabels,
                    datasets: [{
                        label: this.lineChartType === 'all' ? 'Total SMS' : 
                                (this.lineChartType === 'sent' ? 'Sent SMS' : 
                                (this.lineChartType === 'delivered' ? 'Delivered SMS' : 
                                (this.lineChartType === 'undelivered' ? 'Undelivered SMS' : 'Failed SMS'))),
                        data: lineDataValues,
                        backgroundColor: 'rgba(54, 162, 235, 0.2)',
                        borderColor: 'rgba(54, 162, 235, 1)',
                        borderWidth: 1,
                        fill: true,
                        tension: 0.4
                    }]
                };
            }
            
            // Create pie chart data from the counts
            // Since we don't have specific pie chart data in the response,
            // we'll create it from the available counts
            const pieLabels = ['Sent', 'Delivered', 'Undelivered', 'Failed'];
            const pieData = [
                result.sent_count || 0,
                result.delivered_count || 0,
                result.undelivered_count || 0,
                result.failed_count || 0
            ];
            
            this.state.pieChartData = {
                labels: pieLabels,
                datasets: [{
                    data: pieData,
                    backgroundColor: [
                        'rgba(75, 192, 192, 0.7)',  // green for sent
                        'rgba(54, 162, 235, 0.7)',  // blue for delivered
                        'rgba(255, 206, 86, 0.7)',  // yellow for undelivered
                        'rgba(255, 99, 132, 0.7)',  // red for failed
                    ],
                    borderWidth: 1
                }]
            };
            
            // Update charts if they're initialized
            this.updateCharts();
            
        } catch (error) {
            console.error("Failed to load SMS dashboard data:", error);
        }
    }
    
    // Chart filter change handlers
    onChangeLineFilter(event) {
        this.lineChartDays = parseInt(event.target.value) || 7;
        this.loadData();
    }
    
    onChangePieFilter(event) {
        this.pieChartType = event.target.value;
        this.loadData();
    }
    
    // Filter click handlers
    onFilterByTotal() {
        this.actionService.doAction({
            name: 'SMS Messages',
            type: 'ir.actions.act_window',
            res_model: 'wk.sms.sms',
            views: [[false, 'list'], [false, 'form']],
            target: 'current'
        });
    }
    
    onFilterBySent() {
        this.actionService.doAction({
            name: 'Sent SMS',
            type: 'ir.actions.act_window',
            res_model: 'wk.sms.sms',
            domain: [['state', '=', 'sent']],
            views: [[false, 'list'], [false, 'form']],
            target: 'current'
        });
    }
    
    onFilterByDelivered() {
        this.actionService.doAction({
            name: 'Delivered SMS',
            type: 'ir.actions.act_window',
            res_model: 'wk.sms.sms',
            domain: [['state', '=', 'delivered']],
            views: [[false, 'list'], [false, 'form']],
            target: 'current'
        });
    }
    
    onFilterByUndelivered() {
        this.actionService.doAction({
            name: 'Undelivered SMS',
            type: 'ir.actions.act_window',
            res_model: 'wk.sms.sms',
            domain: [['state', '=', 'undelivered']],
            views: [[false, 'list'], [false, 'form']],
            target: 'current'
        });
    }
    
    onFilterByFailed() {
        this.actionService.doAction({
            name: 'Failed SMS',
            type: 'ir.actions.act_window',
            res_model: 'wk.sms.sms',
            domain: [['state', '=', 'failed']],
            views: [[false, 'list'], [false, 'form']],
            target: 'current'
        });
    }
    
    // Action handlers
    onSendSms() {
        this.actionService.doAction({
            name: 'Send SMS',
            type: 'ir.actions.act_window',
            res_model: 'wk.sms.sms',
            views: [[false, 'form']],
            target: 'new'
        });
    }
    
    onConfig() {
        this.actionService.doAction({
            name: 'Gateway Configuration',
            type: 'ir.actions.act_window',
            res_model: 'sms.mail.server',
            views: [[false, 'form']],
            target: 'new'
        });
    }
}

// Register the client action
registry.category("actions").add("sms_notification.dashboard", SmsDashboard);
