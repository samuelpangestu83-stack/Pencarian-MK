// JS kecil untuk tampilan saja. Tanpa JS semua hasil tetap tampil dan tombol "Terapkan" muncul.
(function () {
  "use strict";
  var form = document.getElementById("cari");
  var filters = document.getElementById("filters");
  var wide = window.matchMedia("(min-width: 900px)");

  // Sidebar filter: selalu terbuka di layar lebar, tertutup (tombol "Filter") di HP.
  function syncFilters() { if (filters) filters.open = wide.matches; }
  syncFilters();
  if (wide.addEventListener) wide.addEventListener("change", syncFilters);

  // Fokus otomatis ke kotak cari hanya di layar lebar (di HP keyboard tidak langsung muncul).
  var auto = document.querySelector("[data-autofocus]");
  if (auto && wide.matches) auto.focus();

  // "Cari di" memengaruhi pencarian, jadi langsung kirim ulang form (diberi tahu di petunjuknya).
  if (form) {
    document.querySelectorAll("input[data-resubmit]").forEach(function (el) {
      el.addEventListener("change", function () { form.requestSubmit(); });
    });
  }

  // Filter semester/SKS/jenis: menyembunyikan baris di browser, ranking tidak berubah.
  // Dalam satu kelompok = ATAU, antar kelompok = DAN.
  var facets = document.querySelectorAll("[data-facet]");
  var rows = document.querySelectorAll(".row[data-id]");
  var counter = document.querySelector("[data-visible]");
  var activeN = document.querySelector("[data-active-n]");
  var emptyMsg = document.querySelector("[data-filter-empty]");
  var resets = document.querySelectorAll("[data-reset]");

  function applyFilters() {
    var chosen = {}, active = 0;
    facets.forEach(function (fs) {
      var vals = [];
      fs.querySelectorAll("input:checked").forEach(function (i) { vals.push(i.value); });
      if (vals.length) { chosen[fs.dataset.facet] = vals; active += vals.length; }
    });
    var visible = {};
    rows.forEach(function (row) {
      var ok = Object.keys(chosen).every(function (k) { return chosen[k].indexOf(row.dataset[k]) !== -1; });
      row.hidden = !ok;
      if (ok) visible[row.dataset.id] = true;
    });
    // Blok yang semua barisnya tersembunyi ikut disembunyikan.
    document.querySelectorAll(".block").forEach(function (b) {
      var list = b.querySelector(".list");
      if (list) b.hidden = !list.querySelector(".row:not([hidden])");
    });
    var n = Object.keys(visible).length;
    if (counter) counter.textContent = n;
    if (activeN) activeN.textContent = active ? "(" + active + ")" : "";
    if (emptyMsg) emptyMsg.hidden = !(active && n === 0);
    resets.forEach(function (b) { b.hidden = !active; });
  }
  facets.forEach(function (fs) { fs.addEventListener("change", applyFilters); });
  resets.forEach(function (b) {
    b.addEventListener("click", function () {
      facets.forEach(function (fs) { fs.querySelectorAll("input:checked").forEach(function (i) { i.checked = false; }); });
      applyFilters();
    });
  });

  // Mode Bandingkan: tandai sel mata kuliah yang sama di kedua kolom tabel.
  var table = document.querySelector(".cmp");
  if (table) {
    function mark(e, on) {
      var cell = e.target.closest("td[data-id]");
      if (!cell) return;
      table.querySelectorAll('td[data-id="' + cell.dataset.id + '"]').forEach(function (c) {
        c.classList.toggle("is-pair", on);
      });
    }
    table.addEventListener("mouseover", function (e) { mark(e, true); });
    table.addEventListener("mouseout", function (e) { mark(e, false); });
    table.addEventListener("focusin", function (e) { mark(e, true); });
    table.addEventListener("focusout", function (e) { mark(e, false); });

    // Blok MKU bisa dilipat. Tanpa JS semua baris tetap tampil.
    table.querySelectorAll("[data-fold]").forEach(function (btn) {
      var body = btn.closest("tbody");
      function set(open) {
        body.querySelectorAll("tr:not(.cmp-group)").forEach(function (tr) { tr.hidden = !open; });
        btn.setAttribute("aria-expanded", open);
        btn.textContent = open ? "Sembunyikan" : "Tampilkan";
      }
      btn.hidden = false;
      set(!body.hasAttribute("data-folded"));
      btn.addEventListener("click", function () { set(btn.getAttribute("aria-expanded") !== "true"); });
    });
  }
})();
