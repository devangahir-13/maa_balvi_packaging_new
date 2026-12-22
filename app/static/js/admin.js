/* Admin panel: sidebar toggle, charts, quotation line items, image previews */
(function () {
  "use strict";
  var toggle = document.getElementById("sidebarToggle");
  if (toggle) toggle.addEventListener("click", function () { document.getElementById("adminSidebar").classList.toggle("open"); });

  var dataEl = document.getElementById("chartData");
  if (dataEl && window.Chart) {
    var d = JSON.parse(dataEl.textContent), palette = ["#0a1f44", "#1565d8", "#2a8bf2", "#8aa4d6", "#ffb703", "#4aa3ff", "#37507d", "#c8d9f5", "#0f4c81", "#16325c", "#5b8def", "#9fb7e0"];
    var $ = function (id) { return document.getElementById(id); };
    if ($("enqChart")) new Chart($("enqChart"), { type: "bar", data: { labels: d.months, datasets: [{ label: "Enquiries", data: d.enquiries, backgroundColor: "#1565d8", borderRadius: 6 }] }, options: { plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { precision: 0 } } } } });
    if ($("catChart")) new Chart($("catChart"), { type: "doughnut", data: { labels: d.categories, datasets: [{ data: d.category_counts, backgroundColor: palette }] }, options: { plugins: { legend: { display: false } } } });
    if ($("statusChart")) new Chart($("statusChart"), { type: "doughnut", data: { labels: d.statuses, datasets: [{ data: d.status_counts, backgroundColor: ["#1565d8", "#ffb703", "#2a8bf2", "#198754", "#dc3545", "#0a1f44"] }] }, options: { plugins: { legend: { position: "bottom", labels: { boxWidth: 12 } } } } });
  }

  // Quotation form: dynamic rows and live totals
  var table = document.getElementById("itemsTable");
  if (table) {
    var fmt = function (n) { return "₹" + n.toLocaleString("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 }); };
    var form = document.getElementById("quoteForm");
    function recalc() {
      var sub = 0;
      table.querySelectorAll(".item-row").forEach(function (r) {
        var q = parseFloat(r.querySelector(".qty").value) || 0, p = parseFloat(r.querySelector(".price").value) || 0, t = q * p;
        r.querySelector(".line-total").textContent = fmt(t); sub += t;
      });
      var disc = Math.min(parseFloat(form.elements.discount.value) || 0, sub), tax = (sub - disc) * (parseFloat(form.elements.tax_percent.value) || 0) / 100;
      document.getElementById("tSub").textContent = fmt(sub); document.getElementById("tDis").textContent = "- " + fmt(disc);
      document.getElementById("tTax").textContent = fmt(tax); document.getElementById("tTot").textContent = fmt(sub - disc + tax);
    }
    form.addEventListener("input", recalc);
    table.addEventListener("click", function (e) {
      var btn = e.target.closest(".remove-row");
      if (btn && table.querySelectorAll(".item-row").length > 1) { btn.closest("tr").remove(); recalc(); }
    });
    document.getElementById("addRow").addEventListener("click", function () {
      var tpl = table.querySelector(".item-row").cloneNode(true);
      tpl.querySelectorAll("input").forEach(function (i) { i.value = i.classList.contains("qty") ? 1 : (i.classList.contains("price") ? 0 : ""); });
      table.querySelector("tbody").appendChild(tpl); recalc();
    });
    recalc();
  }

  // Image previews for file inputs
  document.querySelectorAll("input[data-preview]").forEach(function (input) {
    input.addEventListener("change", function () {
      var box = document.querySelector(input.dataset.preview); box.innerHTML = "";
      Array.prototype.forEach.call(input.files, function (f) {
        var img = document.createElement("img"); img.width = 70; img.className = "rounded"; img.src = URL.createObjectURL(f); box.appendChild(img);
      });
    });
  });
})();
