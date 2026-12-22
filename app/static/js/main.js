/* Maa Balvi Packaging - shared behaviour: toasts, confirm dialogs, validation, loading states, enquiry list AJAX */
(function () {
  "use strict";
  var meta = document.querySelector('meta[name="csrf-token"]');
  window.csrfToken = meta ? meta.content : "";

  // Toasts from flashed messages
  document.querySelectorAll(".toast").forEach(function (el) { new bootstrap.Toast(el).show(); });

  // Confirmation dialogs: <form data-confirm="message">
  var modalEl = document.getElementById("confirmModal"), pendingForm = null;
  if (modalEl) {
    var modal = new bootstrap.Modal(modalEl);
    document.addEventListener("submit", function (e) {
      var form = e.target;
      if (form.dataset && form.dataset.confirm && !form.dataset.confirmed) {
        e.preventDefault(); e.stopImmediatePropagation();
        pendingForm = form;
        document.getElementById("confirmText").textContent = form.dataset.confirm;
        modal.show();
      }
    }, true);
    document.getElementById("confirmOk").addEventListener("click", function () {
      if (pendingForm) {
        pendingForm.dataset.confirmed = "1";
        modal.hide();
        showLoading(pendingForm.dataset.loadingText);
        pendingForm.submit();
      }
    });
  }

  function showLoading(text) {
    var o = document.getElementById("loadingOverlay");
    if (!o) return;
    if (text) document.getElementById("loadingText").textContent = text;
    o.classList.remove("d-none");
  }
  window.showLoading = showLoading;

  // Client-side validation (server-side validation always runs too)
  document.querySelectorAll("form.needs-validation").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      var match = form.dataset.match;
      if (match) {
        var names = match.split(","), a = form.elements[names[0]], b = form.elements[names[1]];
        if (a && b) b.setCustomValidity(a.value !== b.value ? "Passwords do not match" : "");
      }
      if (!form.checkValidity()) {
        e.preventDefault(); e.stopPropagation();
        form.classList.add("was-validated");
        return;
      }
      var btn = form.querySelector("button[data-loading]");
      if (form.dataset.loadingText) showLoading(form.dataset.loadingText);
      else if (btn) { setTimeout(function () { btn.disabled = true; btn.insertAdjacentHTML("afterbegin", '<span class="spinner-border spinner-border-sm me-2"></span>'); }, 0); }
    });
  });

  function toast(message, kind) {
    var box = document.querySelector(".toast-container");
    if (!box) return;
    var el = document.createElement("div");
    el.className = "toast align-items-center text-bg-" + kind + " border-0";
    el.setAttribute("role", "alert");
    var wrap = document.createElement("div"); wrap.className = "d-flex";
    var body = document.createElement("div"); body.className = "toast-body"; body.textContent = message;
    wrap.appendChild(body); el.appendChild(wrap); box.appendChild(el);
    new bootstrap.Toast(el, { delay: 3500 }).show();
  }
  window.showToast = toast;

  // Scroll reveal + animated counters
  var io = "IntersectionObserver" in window ? new IntersectionObserver(function (entries) {
    entries.forEach(function (en) {
      if (!en.isIntersecting) return;
      en.target.classList.add("in");
      var c = en.target.querySelector("[data-count]");
      if (c) countUp(c);
      io.unobserve(en.target);
    });
  }, { threshold: 0.15 }) : null;
  document.querySelectorAll(".reveal").forEach(function (el) { io ? io.observe(el) : el.classList.add("in"); });
  function countUp(el) {
    var raw = el.dataset.count, n = parseInt(raw, 10);
    if (isNaN(n)) return;
    var suffix = raw.replace(/^[0-9]+/, ""), start = null;
    function step(ts) { start = start || ts; var p = Math.min((ts - start) / 1200, 1); el.textContent = Math.floor(p * n) + suffix; if (p < 1) requestAnimationFrame(step); }
    requestAnimationFrame(step);
  }

  // Header: shrink on scroll, scroll-progress bar, back-to-top button
  var header = document.getElementById("siteHeader"), bar = document.getElementById("scrollProgress"), top = document.getElementById("toTop");
  function onScroll() {
    var y = window.pageYOffset || document.documentElement.scrollTop, h = document.documentElement.scrollHeight - window.innerHeight;
    if (header) header.classList.toggle("scrolled", y > 20);
    if (bar) bar.style.width = (h > 0 ? Math.min(100, y / h * 100) : 0) + "%";
    if (top) top.classList.toggle("show", y > 500);
  }
  window.addEventListener("scroll", onScroll, { passive: true }); onScroll();
  if (top) top.addEventListener("click", function () { window.scrollTo({ top: 0, behavior: "smooth" }); });

  // Close the mobile menu after choosing a plain link
  document.querySelectorAll("#mainNav .nav-link:not(.dropdown-toggle), #mainNav .dropdown-item, #mainNav .nav-actions a.btn").forEach(function (a) {
    a.addEventListener("click", function () {
      var el = document.getElementById("mainNav"), inst = el && bootstrap.Offcanvas.getInstance(el);
      if (inst && window.innerWidth < 1200) inst.hide();
    });
  });

  // Gentle 3D tilt on cards (mouse devices only)
  if (window.matchMedia("(hover: hover) and (pointer: fine)").matches && !window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    document.querySelectorAll(".tilt").forEach(function (card) {
      card.addEventListener("mousemove", function (e) {
        var r = card.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - .5, y = (e.clientY - r.top) / r.height - .5;
        card.style.transform = "perspective(900px) rotateX(" + (-y * 5) + "deg) rotateY(" + (x * 6) + "deg) translateY(-4px)";
      });
      card.addEventListener("mouseleave", function () { card.style.transform = ""; });
    });
  }

  // Product gallery thumbs + image modal
  document.querySelectorAll(".thumb").forEach(function (t) { t.addEventListener("click", function () { document.getElementById("mainImage").src = t.dataset.full; }); });
  var imgModal = document.getElementById("imgModal");
  if (imgModal) imgModal.addEventListener("show.bs.modal", function (e) {
    var src = e.relatedTarget.dataset.src; document.getElementById("imgFull").src = src; document.getElementById("imgTitle").textContent = e.relatedTarget.dataset.title;
  });
})();
