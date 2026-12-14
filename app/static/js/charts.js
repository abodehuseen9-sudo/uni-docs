/**
 * charts.js — Chart.js initialization helpers for the dashboard.
 * Expects Chart.js to be loaded from CDN before this script.
 */
(function () {
  'use strict';

  const BRAND = {
    primary:  '#d4af37',
    gold:     '#fbbf24',
    success:  '#10b981',
    warning:  '#f59e0b',
    danger:   '#ef4444',
    info:     '#38bdf8',
    purple:   '#c084fc',
  };

  /** Create a doughnut chart for document status distribution. */
  function initStatusDonut(canvasId, data) {
    const ctx = document.getElementById(canvasId);
    if (!ctx || typeof Chart === 'undefined') return;
    new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: ['Pending', 'Under Review', 'Approved', 'Rejected'],
        datasets: [{
          data: [data.pending || 0, data.review || 0, data.approved || 0, data.rejected || 0],
          backgroundColor: [BRAND.warning, BRAND.info, BRAND.success, BRAND.danger],
          borderWidth: 2,
          borderColor: '#0f0f15',
          hoverOffset: 8,
        }],
      },
      options: {
        responsive: true,
        cutout: '70%',
        plugins: {
          legend: { position: 'bottom', labels: { padding: 16, font: { size: 12 } } },
          tooltip: { callbacks: {
            label: function (ctx) { return ` ${ctx.label}: ${ctx.parsed}`; },
          }},
        },
      },
    });
  }

  /** Create a bar chart for monthly document volume. */
  function initMonthlyBar(canvasId, labels, counts) {
    const ctx = document.getElementById(canvasId);
    if (!ctx || typeof Chart === 'undefined') return;
    new Chart(ctx, {
      type: 'bar',
      data: {
        labels: labels,
        datasets: [{
          label: 'Documents',
          data: counts,
          backgroundColor: BRAND.primary + 'CC',
          borderColor: BRAND.primary,
          borderWidth: 1,
          borderRadius: 6,
          borderSkipped: false,
        }],
      },
      options: {
        responsive: true,
        plugins: { legend: { display: false } },
        scales: {
          y: { beginAtZero: true, grid: { color: 'rgba(0,0,0,0.05)' }, ticks: { precision: 0 } },
          x: { grid: { display: false } },
        },
      },
    });
  }

  /** Create a line chart for workflow activity. */
  function initWorkflowLine(canvasId, labels, approvedData, rejectedData) {
    const ctx = document.getElementById(canvasId);
    if (!ctx || typeof Chart === 'undefined') return;
    new Chart(ctx, {
      type: 'line',
      data: {
        labels: labels,
        datasets: [
          {
            label: 'Approved',
            data: approvedData,
            borderColor: BRAND.success,
            backgroundColor: BRAND.success + '20',
            fill: true,
            tension: 0.4,
          },
          {
            label: 'Rejected',
            data: rejectedData,
            borderColor: BRAND.danger,
            backgroundColor: BRAND.danger + '20',
            fill: true,
            tension: 0.4,
          },
        ],
      },
      options: {
        responsive: true,
        plugins: { legend: { position: 'top' } },
        scales: {
          y: { beginAtZero: true, ticks: { precision: 0 } },
          x: { grid: { display: false } },
        },
      },
    });
  }

  // Expose helpers globally so Jinja2 templates can call them
  window.UniCharts = { initStatusDonut, initMonthlyBar, initWorkflowLine };
})();
