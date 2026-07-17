(function () {
  let chartInstance = null;

  function themeColors() {
    const isLight = document.documentElement.getAttribute("data-theme") === "light";
    return {
      line: isLight ? "#6a45f0" : "#8b6bff",
      fill: isLight ? "rgba(106,69,240,0.12)" : "rgba(139,107,255,0.18)",
      grid: isLight ? "rgba(16,20,40,0.08)" : "rgba(255,255,255,0.08)",
      text: isLight ? "#4a5170" : "#aab2cf",
    };
  }

  function renderChart(canvas, series, base, target) {
    const colors = themeColors();
    const labels = series.map((point) => point.date);
    const values = series.map((point) => point.rate);

    if (chartInstance) chartInstance.destroy();
    chartInstance = new Chart(canvas.getContext("2d"), {
      type: "line",
      data: {
        labels,
        datasets: [{
          label: `${base}/${target}`,
          data: values,
          borderColor: colors.line,
          backgroundColor: colors.fill,
          borderWidth: 2.5,
          pointRadius: 0,
          pointHoverRadius: 5,
          tension: 0.35,
          fill: true,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: "#10152a",
            titleColor: "#f3f5ff",
            bodyColor: "#aab2cf",
            padding: 12,
            cornerRadius: 10,
            displayColors: false,
          },
        },
        scales: {
          x: {
            grid: { display: false },
            ticks: { color: colors.text, maxTicksLimit: 8, font: { family: "JetBrains Mono", size: 10 } },
          },
          y: {
            grid: { color: colors.grid },
            ticks: { color: colors.text, font: { family: "JetBrains Mono", size: 10 } },
          },
        },
      },
    });
  }

  async function loadRange(days) {
    const canvas = document.getElementById("rate-chart");
    if (!canvas) return;
    const base = canvas.dataset.base;
    const target = canvas.dataset.target;

    const res = await fetch(`/api/timeseries/?base=${base}&target=${target}&days=${days}`);
    const data = await res.json();
    if (!data.success) return;
    renderChart(canvas, data.series, base, target);

    const liveBadge = document.getElementById("chart-live-badge");
    if (liveBadge) liveBadge.classList.toggle("offline", !data.is_live);
  }

  document.addEventListener("DOMContentLoaded", function () {
    const canvas = document.getElementById("rate-chart");
    if (!canvas) return;

    const initialSeries = JSON.parse(document.getElementById("initial-series-data").textContent);
    renderChart(canvas, initialSeries, canvas.dataset.base, canvas.dataset.target);

    document.querySelectorAll(".range-tab").forEach((tab) => {
      tab.addEventListener("click", () => {
        document.querySelectorAll(".range-tab").forEach((t) => t.classList.remove("active"));
        tab.classList.add("active");
        loadRange(tab.dataset.days);
        const url = new URL(window.location);
        url.searchParams.set("days", tab.dataset.days);
        window.history.replaceState({}, "", url);
      });
    });
  });
})();
