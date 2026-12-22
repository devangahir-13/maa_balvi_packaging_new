/* Contact page map (Leaflet + OpenStreetMap tiles) */
(function () {
  var el = document.getElementById("map");
  if (!el || typeof L === "undefined") return;
  var lat = parseFloat(el.dataset.lat), lng = parseFloat(el.dataset.lng);
  if (isNaN(lat) || isNaN(lng)) { lat = 22.3039; lng = 70.8022; }
  var map = L.map(el).setView([lat, lng], 13);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 19, attribution: "&copy; OpenStreetMap contributors" }).addTo(map);
  L.marker([lat, lng]).addTo(map).bindPopup(document.createTextNode(el.dataset.label || "Our location").textContent);
})();
