const canvas = document.getElementById("activity-chart");
const chartData = document.getElementById("activity-data");

if (canvas && chartData && typeof window.Chart === "function") {
    const data = JSON.parse(chartData.textContent);
    const datasets = [
        { label: "Produced", data: data.production, backgroundColor: "#26725e", borderRadius: 5 },
    ];

    if (data.sales) {
        datasets.push({ label: "Sold", data: data.sales, backgroundColor: "#5175aa", borderRadius: 5 });
    }

    canvas.parentElement.hidden = false;
    new window.Chart(canvas, {
        type: "bar",
        data: { labels: data.labels, datasets },
        options: {
            maintainAspectRatio: false,
            scales: {
                x: { grid: { display: false } },
                y: { beginAtZero: true, ticks: { precision: 0 } },
            },
        },
    });
    document.querySelector(".activity-data").open = false;
}
