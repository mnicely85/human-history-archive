// Reuse the archive's reading size in the standalone XHTML documents.
// Reading must still work with storage disabled or unavailable.
const readingSize = (() => {
  const key = "archive.readingSize";
  let size = 18;
  try {
    const saved = Number(localStorage.getItem(key));
    if (saved >= 14 && saved <= 32) size = saved;
  } catch { /* Keep the default for private or restricted contexts. */ }

  function apply() {
    document.documentElement.style.setProperty("--reading-size", size / 16 + "rem");
    const output = document.getElementById("currentSize");
    if (output) output.textContent = size + " px";
  }

  apply();
  return {
    adjust(delta) {
      size = Math.min(32, Math.max(14, size + delta));
      apply();
      try { localStorage.setItem(key, String(size)); }
      catch { /* This page still reflects the selected size. */ }
    },
    apply
  };
})();
