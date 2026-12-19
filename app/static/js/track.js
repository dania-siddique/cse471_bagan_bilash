// Live delivery map (Mrittika). Asks the server where the courier is every
// 3 seconds and moves the 🛵 marker. Map tiles come from OpenStreetMap via Leaflet.
(function () {
  const el = document.getElementById("map");
  if (!el || !window.L) return;
  const orderId = el.dataset.order;
  const hub = [Number(el.dataset.hubLat), Number(el.dataset.hubLng)];

  const map = L.map(el).setView(hub, 13);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: "© OpenStreetMap contributors",
  }).addTo(map);

  const icon = (emoji) => L.divIcon({ html: `<span class="map-pin">${emoji}</span>`, className: "", iconSize: [28, 28] });
  L.marker(hub, { icon: icon("🌿") }).addTo(map).bindPopup("Bagan Bilash hub");
  let courier = null;
  let home = null;
  let timer = null;

  async function update() {
    const res = await fetch(`/api/orders/${orderId}/location`);
    if (!res.ok) return;
    const data = await res.json();
    const pos = [data.courier.lat, data.courier.lng];
    if (!home) {
      const dest = [data.destination.lat, data.destination.lng];
      home = L.marker(dest, { icon: icon("🏠") }).addTo(map).bindPopup("Delivery address");
      L.polyline([hub, dest], { color: "#2f7d4a", dashArray: "6 8" }).addTo(map);
      map.fitBounds([hub, dest], { padding: [40, 40] });
    }
    if (!courier) courier = L.marker(pos, { icon: icon("🛵") }).addTo(map);
    else courier.setLatLng(pos);

    document.getElementById("track-status").textContent = data.status;
    document.getElementById("track-progress").textContent = data.progress;
    document.getElementById("track-bar").style.width = data.progress + "%";
    if ((data.status === "Delivered" || data.status === "Cancelled") && timer) clearInterval(timer);
  }

  update();
  timer = setInterval(update, 3000);
})();
