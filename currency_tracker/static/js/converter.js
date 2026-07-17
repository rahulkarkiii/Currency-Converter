(function () {
  function debounce(fn, wait) {
    let t;
    return function (...args) {
      clearTimeout(t);
      t = setTimeout(() => fn.apply(this, args), wait);
    };
  }

  /**
   * Turns a plain <select class="currency-select"> into a searchable
   * dropdown (flag + code + name) while keeping the original <select>
   * in the DOM (hidden) so normal Django form submission still works.
   */
  function enhanceSelect(select) {
    if (select.dataset.enhanced) return;
    select.dataset.enhanced = "true";

    const currencies = window.CURRENCY_LIST || [];
    const wrapper = document.createElement("div");
    wrapper.className = "search-wrap";

    const display = document.createElement("button");
    display.type = "button";
    display.className = "form-control flex-between";
    display.style.cursor = "pointer";

    const resultsBox = document.createElement("div");
    resultsBox.className = "glass search-results";
    resultsBox.style.display = "none";

    const searchInput = document.createElement("input");
    searchInput.type = "text";
    searchInput.className = "form-control mb-8";
    searchInput.placeholder = "Search currency or country…";

    resultsBox.appendChild(searchInput);
    const list = document.createElement("div");
    resultsBox.appendChild(list);

    function currencyByCode(code) {
      return currencies.find((c) => c.code === code) || { code, name: code, flag: "🏳️" };
    }

    function renderDisplay() {
      const info = currencyByCode(select.value);
      display.innerHTML = `<span>${info.flag} <strong>${info.code}</strong> <span class="text-muted">${info.name}</span></span><span class="text-dim">▾</span>`;
    }

    function renderList(filter) {
      const q = (filter || "").toLowerCase();
      const matches = currencies.filter(
        (c) => !q || c.code.toLowerCase().includes(q) || c.name.toLowerCase().includes(q) || (c.country || "").toLowerCase().includes(q)
      ).slice(0, 40);
      list.innerHTML = matches.map((c) => `
        <div class="search-result-item" data-code="${c.code}">
          <span style="font-size:1.3rem">${c.flag}</span>
          <span><strong>${c.code}</strong> <span class="text-muted text-sm">${c.name}</span></span>
        </div>`).join("") || `<div class="text-dim text-sm" style="padding:10px;">No matches</div>`;
    }

    list.addEventListener("click", (e) => {
      const item = e.target.closest(".search-result-item");
      if (!item) return;
      select.value = item.dataset.code;
      select.dispatchEvent(new Event("change", { bubbles: true }));
      renderDisplay();
      resultsBox.style.display = "none";
    });

    searchInput.addEventListener("input", () => renderList(searchInput.value));

    display.addEventListener("click", () => {
      const isOpen = resultsBox.style.display !== "none";
      document.querySelectorAll(".search-results").forEach((el) => (el.style.display = "none"));
      resultsBox.style.display = isOpen ? "none" : "block";
      if (!isOpen) {
        renderList("");
        searchInput.value = "";
        searchInput.focus();
      }
    });

    document.addEventListener("click", (e) => {
      if (!wrapper.contains(e.target)) resultsBox.style.display = "none";
    });

    select.style.display = "none";
    select.parentNode.insertBefore(wrapper, select);
    wrapper.appendChild(select);
    wrapper.appendChild(display);
    wrapper.appendChild(resultsBox);
    renderDisplay();
  }

  function initSwap() {
    const swapBtn = document.getElementById("swap-currencies");
    if (!swapBtn) return;
    swapBtn.addEventListener("click", () => {
      const from = document.getElementById("id_from_currency");
      const to = document.getElementById("id_to_currency");
      if (!from || !to) return;
      const tmp = from.value;
      from.value = to.value;
      to.value = tmp;
      from.dispatchEvent(new Event("change", { bubbles: true }));
      to.dispatchEvent(new Event("change", { bubbles: true }));
      liveConvert();
    });
  }

  async function liveConvert() {
    const amountEl = document.getElementById("id_amount");
    const fromEl = document.getElementById("id_from_currency");
    const toEl = document.getElementById("id_to_currency");
    const panel = document.getElementById("result-panel");
    if (!amountEl || !fromEl || !toEl || !panel) return;

    const amount = parseFloat(amountEl.value || "0");
    if (!amount || amount <= 0) return;

    panel.classList.add("is-loading");
    try {
      const res = await fetch(`/api/convert/?amount=${amount}&from=${fromEl.value}&to=${toEl.value}`);
      const data = await res.json();
      if (!data.success) return;
      document.getElementById("result-figure").textContent =
        `${data.result.toLocaleString(undefined, { maximumFractionDigits: 4 })} ${data.to}`;
      document.getElementById("result-rate").textContent =
        `1 ${data.from} = ${data.rate.toFixed(6)} ${data.to}`;
      const dot = document.getElementById("result-live-dot");
      if (dot) dot.classList.toggle("offline", !data.is_live);
      panel.style.display = "block";
    } catch (e) {
      /* silent */
    } finally {
      panel.classList.remove("is-loading");
    }
  }

  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("select.currency-select").forEach(enhanceSelect);
    initSwap();

    const amountEl = document.getElementById("id_amount");
    const fromEl = document.getElementById("id_from_currency");
    const toEl = document.getElementById("id_to_currency");
    const debounced = debounce(liveConvert, 400);
    if (amountEl) amountEl.addEventListener("input", debounced);
    if (fromEl) fromEl.addEventListener("change", debounced);
    if (toEl) toEl.addEventListener("change", debounced);
  });
})();
