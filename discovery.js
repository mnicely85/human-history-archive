// Only summaries from the build are loaded on the archive landing page.
const articles = publicationIndex.filter(x => x.kind === "Article");
const documents = publicationIndex.filter(x => x.kind === "Document");
const books = publicationIndex.filter(x => x.kind === "Book");

function cardLink(item) {
  const a = document.createElement("a");
  a.className = "publication-link";
  a.href = item.url;
  a.textContent = item.kind + " · " + item.title;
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
    articles.length + " articles",
    events.length + " events",
    statistics.excerpts + " excerpts",
    statistics.collections + " archival collections"
  ].join("  ·  ");
  home.append(stats);
  if (previewBuild) {
    const note = document.createElement("p");
    note.textContent = "Private preview · Counts include readings awaiting approval.";
    home.append(note);
  }
  if (articles.length) {
    nav.children[1].before(browse("articles", "Articles"));
    const item = articles[0];
    const lead = browse("articles", "");
    lead.href = item.url;
    lead.className = "lead-story";
    const tag = document.createElement("span");
    tag.className = "eyebrow";
    tag.textContent = (item.status === "review" ? "Article preview" : "Featured article") +
      "  /  " + item.minutes + " min read";
    const title = document.createElement("h2");
    title.textContent = item.title;
    const copy = document.createElement("p");
    copy.textContent = item.summary;
    lead.append(tag, title, copy, "Read the article →");
    home.append(lead);
  }
  if (documents.length) {
    const link = browse("documents", "Browse individual documents →");
    link.className = "publication-link";
    home.append(link);
    document.getElementById("archive").querySelector(".section-head").after(link.cloneNode(true));
  }
  const shelf = document.getElementById("bookShelf");
  const library = browse("books", "Browse by edition (" + statistics.editions + ") →");
  library.className = "publication-link";
  shelf.append(library);
}

feature();
