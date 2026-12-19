// The complete directory is also readable with scripting disabled.
const directory = document.querySelector(".short-directory");
const form = directory.querySelector("form");
const tiles = Array.from(directory.querySelectorAll(".teaser"));
const eras = directory.querySelector("#eras");
const groups = Array.from(directory.querySelectorAll(".era-group"), section => ({
  section, jump: eras.querySelector('a[href="#' + section.id + '"]')
}));
function showEras() {
  if (location.hash === "#eras") eras.open = true;
}
showEras();
window.addEventListener("hashchange", showEras);
eras.addEventListener("click", e => {
  if (e.target.closest("a")) eras.open = false;
});
directory.querySelectorAll(".era-return").forEach(a => a.addEventListener("click", () => {
  eras.open = true;
}));
const total = directory.querySelector('[role="status"]');
const params = new URLSearchParams(location.search);
const fields = ["q", "era", "time"].map(name => form.elements.namedItem(name));
for (const field of fields) {
  field.value = params.get(field.name) || "";
  if (!field.value) field.value = "";
}
function filterReadings() {
  const [term, era, length] = fields.map(field => field.value.trim());
  const words = term.toLowerCase().split(/\s+/);
  const [min, max] = length.split("-").map(Number);
  let count = 0;
  for (const tile of tiles) {
    const minutes = Number(tile.dataset.minutes);
    const haystack = (tile.dataset.era + " " + tile.textContent + " " + tile.dataset.keywords).toLowerCase();
    tile.hidden = (era && tile.dataset.era !== era) ||
      (length && (minutes < min || minutes > max)) ||
      !words.every(word => haystack.includes(word));
    if (!tile.hidden) count++;
  }
  for (const {section, jump} of groups) {
    const matches = section.querySelectorAll(".teaser:not([hidden])").length;
    section.hidden = jump.hidden = !matches;
    jump.setAttribute("aria-label", section.querySelector("h2").textContent + ", " +
      matches + (matches === 1 ? " reading" : " readings"));
    jump.querySelector("b").textContent = matches + " →";
  }
  eras.hidden = !count;
  total.textContent = count ? count + (count === 1 ? " reading" : " readings") :
    "No readings match. Try another era or clear the filters.";
  const url = new URL(location.href);
  for (const field of fields) {
    if (field.value) url.searchParams.set(field.name, field.value);
    else url.searchParams.delete(field.name);
  }
  history.replaceState(null, "", url);
}
form.hidden = false;
form.addEventListener("input", filterReadings);
form.addEventListener("submit", event => { event.preventDefault(); filterReadings(); });
form.addEventListener("reset", event => {
  event.preventDefault();
  for (const field of fields) field.value = "";
  filterReadings();
  fields[0].focus();
});
filterReadings();
