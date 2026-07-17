(function () {
  const TICKER_PAIRS = [
    ["USD", "EUR"], ["USD", "GBP"], ["USD", "JPY"], ["EUR", "GBP"],
    ["USD", "CHF"], ["USD", "CAD"], ["USD", "AUD"], ["USD", "CNY"],
    ["USD", "INR"], ["GBP", "JPY"], ["USD", "SGD"], ["EUR", "JPY"],
  ];
  const STORAGE_KEY = "ect-ticker-prev";

  function loadPrev() {
    try { return JSON.parse(sessionStorage.getItem(STORAGE_KEY) || "{}"); }
    catch (e) { return {}; }
  }
  function savePrev(data) {
    try { sessionStorage.setItem(STORAGE_KEY, JSON.stringify(data)); }
    catch (e) { /* ignore */ }
  }

  function renderTicker(track, rates, prev) {
    const items = TICKER_PAIRS.map(([base, target]) => {
      const key = `${base}${target}`;
      const rate = rates[key];
      if (rate === undefined) return "";
      const prevRate = prev[key];
      let deltaClass = "flat", arrow = "•";
      if (prevRate !== undefined) {
        if (rate > prevRate) { deltaClass = "up"; arrow = "▲"; }
        else if (rate < prevRate) { deltaClass = "down"; arrow = "▼"; }
      }
      return `<div class="ticker-item">
        <span class="pair">${base}/${target}</span>
        <span>${rate.toFixed(4)}</span>
        <span class="delta ${deltaClass}">${arrow}</span>
      </div>`;
    }).join("");
    // Duplicate content so the CSS translateX(-50%) loop is seamless.
    track.innerHTML = items + items;
  }

  async function fetchAndRender() {
    const track = document.getElementById("ticker-track");
    const statusDot = document.getElementById("ticker-status");
    if (!track) return;

    try {
      const uniqueBases = [...new Set(TICKER_PAIRS.map((p) => p[0]))];
      const rates = {};
      for (const base of uniqueBases) {
        const symbols = TICKER_PAIRS.filter((p) => p[0] === base).map((p) => p[1]);
        const res = await fetch(`/api/rates/?base=${base}&symbols=${symbols.join(",")}`);
        const data = await res.json();
        if (data.success) {
          symbols.forEach((s) => { rates[`${base}${s}`] = data.rates[s]; });
          if (statusDot) statusDot.classList.toggle("offline", !data.is_live);
        }
      }
      const prev = loadPrev();
      renderTicker(track, rates, prev);
      savePrev(rates);
    } catch (e) {
      /* Silent fail: keep whatever was last rendered. */
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    if (document.getElementById("ticker-track")) {
      fetchAndRender();
      setInterval(fetchAndRender, 60000);
    }
  });
})();
