<template>
  <div class="chart-canvas">
    <canvas ref="canvas" :aria-label="title" role="img"></canvas>
  </div>
</template>

<script>
import { Chart, registerables } from "chart.js";

Chart.register(...registerables);

export default {
  name: "ChartCanvas",
  props: {
    rows: { type: Array, default: () => [] },
    title: { type: String, default: "" },
    yLabel: { type: String, default: "Value" },
    kind: { type: String, default: "line" },
  },
  data() { return { chart: null }; },
  watch: {
    rows: { deep: true, handler() { this.renderChart(); } },
  },
  mounted() { this.renderChart(); },
  beforeUnmount() { if (this.chart) this.chart.destroy(); },
  methods: {
    renderChart() {
      if (!this.$refs.canvas) return;
      if (this.chart) this.chart.destroy();
      const isHistogram = this.kind === "histogram";
      const points = (this.rows || []).slice(1);
      const data = isHistogram
        ? points.map((row) => Number(row[0])).filter(Number.isFinite)
        : points.map((row) => ({ label: new Date(row[0]).toLocaleString(), value: Number(row[1]) })).filter((point) => Number.isFinite(point.value));
      let labels = [];
      let values = [];
      if (isHistogram) {
        const bins = new Map();
        data.forEach((value) => {
          const bin = Math.floor(value);
          bins.set(bin, (bins.get(bin) || 0) + 1);
        });
        labels = Array.from(bins.keys()).sort((a, b) => a - b).map((bin) => String(bin));
        values = labels.map((label) => bins.get(Number(label)));
      }
      const color = "#842b35";
      this.chart = new Chart(this.$refs.canvas, {
        type: isHistogram ? "bar" : "line",
        data: isHistogram
          ? { labels, datasets: [{ label: "Measurements", data: values, backgroundColor: "rgba(132,43,53,.78)", borderRadius: 5, maxBarThickness: 36 }] }
          : { labels: data.map((point) => point.label), datasets: [{ label: this.rows[0] && this.rows[0][1] || "Measurement", data: data.map((point) => point.value), borderColor: color, backgroundColor: "rgba(132,43,53,.12)", fill: true, tension: .35, pointRadius: data.length > 80 ? 0 : 2, pointHoverRadius: 5, borderWidth: 2 }] },
        options: {
          responsive: true, maintainAspectRatio: false,
          interaction: { intersect: false, mode: "index" },
          plugins: {
            legend: { display: false },
            title: { display: Boolean(this.title), text: this.title, align: "start", color: "#18363d", padding: { bottom: 22 }, font: { size: 15, weight: "600" } },
            tooltip: { backgroundColor: "#173f48", padding: 12, displayColors: false },
          },
          scales: {
            x: isHistogram
              ? { grid: { display: false }, ticks: { color: "#718083" }, title: { display: true, text: "Measurement value", color: "#718083" } }
              : { grid: { display: false }, ticks: { color: "#718083", maxTicksLimit: 7, maxRotation: 0 } },
            y: { beginAtZero: false, grid: { color: "#eee7d3" }, ticks: { color: "#718083" }, title: { display: true, text: isHistogram ? "Count" : this.yLabel, color: "#718083" } },
          },
        },
      });
    },
  },
};
</script>

<style scoped>
.chart-canvas { position: relative; width: 100%; height: 310px; }
</style>
