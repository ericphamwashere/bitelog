// BiteLog search page: small progressive enhancements.
// The form works without JavaScript; this only adds auto-submit on filter
// changes and a visible "Searching…" state while the next page loads.
(function () {
  var form = document.getElementById("search-form");
  if (!form) return;
  var results = document.getElementById("results");
  var note = results && results.querySelector(".loading-note");

  function showLoading() {
    if (!results) return;
    results.classList.add("is-loading");
    results.setAttribute("aria-busy", "true");
    if (note) note.hidden = false;
  }

  form.addEventListener("submit", function () {
    // Drop empty fields so URLs stay short and readable (e.g. ?city=Tempe).
    Array.prototype.forEach.call(form.elements, function (el) {
      if (el.name && (!el.value || el.value === el.dataset.default)) el.disabled = true;
    });
    showLoading();
  });

  Array.prototype.forEach.call(form.querySelectorAll("[data-autosubmit]"), function (el) {
    el.addEventListener("change", function () {
      form.requestSubmit ? form.requestSubmit() : form.submit();
    });
  });

  // Pressing Escape inside the search box clears it.
  var q = document.getElementById("q");
  if (q) {
    q.addEventListener("keydown", function (e) {
      if (e.key === "Escape" && q.value) { q.value = ""; e.preventDefault(); }
    });
  }

  // Restore controls if the page is shown again from the back/forward cache.
  window.addEventListener("pageshow", function () {
    Array.prototype.forEach.call(form.elements, function (el) { el.disabled = false; });
    if (results) { results.classList.remove("is-loading"); results.removeAttribute("aria-busy"); }
    if (note) note.hidden = true;
  });
})();
