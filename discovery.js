// Only summaries from the build are loaded on the archive landing page.
const articles = publicationIndex.filter(x => x.kind === "Article");
const documents = publicationIndex.filter(x => x.kind === "Document");
const books = publicationIndex.filter(x => x.kind === "Book");

function cardLink(item) {
  const a = document.createElement("a");
  a.className = "publication-link";
  a.href = item.url;
  a.textContent = (item.kind === "Article" ? item.minutes + " min read" : item.kind) + " · " + item.title;
  return a;
}

function relatedTo(ids) {
  const matches = publicationIndex.filter(item =>
    item.records?.some(id => ids.includes(id)));
  return matches.map(item => cardLink(item).outerHTML).join("");
}

function showMatches(query, period, type, evidence, region, kind) {
  const box = document.getElementById("relatedResults");
  box.replaceChildren();
  const eraLink = document.getElementById("eraReads");
  if (eraLink) {
    const count = articles.filter(x => x.period === period).length;
    eraLink.hidden = !count;
    eraLink.textContent = "Short Reads · " + period + " (" + count + ") →";
    eraLink.href = "pages/articles.html?era=" + encodeURIComponent(period);
  }
  if ((!query && !period && !region) || type || evidence || kind) return;
  const matches = publicationIndex.filter(item => {
    const text = [item.title, item.author, item.summary, item.period, item.type,
                  ...item.regions, ...(item.categories || [])].join(" ").toLowerCase();
    return text.includes(query) && (!period || item.period === period) &&
      (!region || item.regions.includes(region));
  });
  if (!matches.length) return;
  const more = document.createElement("details");
  const heading = document.createElement("summary");
  heading.textContent = "Related reading (" + matches.length + ")";
  more.append(heading, ...matches.map(cardLink));
  more.open = matches.length <= 4;
  box.append(more);
}

function browse(key, title) {
  const a = document.createElement("a");
  a.href = "pages/" + key + ".html";
  a.textContent = title;
  return a;
}

function feature() {
  const nav = document.getElementById("mainNav");
  const home = document.getElementById("highlights");
  nav.append(browse("shelf","My shelf"));
  const stats = document.createElement("p");
  stats.className = "archive-counts";
  stats.textContent = [
    statistics.records + " records",
    statistics.completeWorks + " complete works",
    articles.length + " short reads",
    events.length + " events",
    statistics.collections + " archival collections"
  ].join("  ·  ");
  home.append(stats);
  if (previewBuild) {
    const note = document.createElement("p");
    note.textContent = "Private preview · Counts include readings awaiting approval.";
    home.append(note);
  }
  if (articles.length) {
    nav.children[1].before(browse("articles", "Short Reads"));
    const paths = document.createElement("div");
    paths.className = "reading-paths";
    const short = browse("articles", "Short Reads · 5–10 min →");
    const full = browse("books", "Browse books →");
    paths.append(short, full);
    document.querySelector(".hero-inner").append(paths);
    const shelf = document.getElementById("bookShelf");
    const collection = browse("articles", "Browse Short Reads by era →");
    collection.className = "publication-link";
    shelf.append(collection);
    const eraLink = browse("articles", "");
    eraLink.className = "publication-link";
    eraLink.id = "eraReads";
    eraLink.hidden = true;
    document.getElementById("relatedResults").before(eraLink);
    const item = articles[0];
    const lead = browse("articles", "");
    lead.href = item.url;
    lead.className = "lead-story";
    const tag = document.createElement("span");
    tag.className = "eyebrow";
    tag.textContent = (item.status === "review" ? "Reading preview" : "Featured short read") +
      "  /  " + item.minutes + " min read";
    const title = document.createElement("h2");
    title.textContent = item.title;
    const copy = document.createElement("p");
    copy.textContent = item.summary;
    lead.append(tag, title, copy, "Read the excerpt →");
    home.append(lead);
  }
  if (documents.length) {
    const link = browse("documents", "Browse individual documents →");
    link.className = "publication-link";
    home.append(link);
    document.getElementById("archive").querySelector(".section-head").after(link.cloneNode(true));
  }
  const shelf = document.getElementById("bookShelf");
  const library = browse("books", "Browse books (" + statistics.editions + ") →");
  library.className = "publication-link";
  shelf.append(library);
}

feature();

function shortLinks(id) {
  return articles.filter(item => item.records.includes(id))
    .map(item => cardLink(item).outerHTML).join("");
}
