(() => {
  const menu = document.getElementById("exploreMenu");
  if (!menu) return;
  document.addEventListener("click", e => {
    if (!menu.contains(e.target) || e.target.closest("a")) menu.open = false;
  });
  document.addEventListener("keydown", e => {
    if (menu.open && e.key === "Escape") {
      menu.open = false;
      menu.querySelector("summary").focus();
    }
  });
  document.addEventListener("focusin", e => {
    if (!menu.contains(e.target)) menu.open = false;
  });
  window.addEventListener("pageshow", () => { menu.open = false; });
  function openLicence() {
    const licence = document.getElementById("source-licence");
    if (licence && location.hash === "#source-licence") licence.open = true;
  }
  window.addEventListener("hashchange", openLicence);
  document.querySelectorAll('a[href="#source-licence"]').forEach(link =>
    link.addEventListener("click", () => {document.getElementById("source-licence").open = true;}));
  openLicence();
})();
