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

// The build appends the mapping between preserved EPUB folders and editions.
const libraryReader = (() => {
  const root = document.documentElement;
  const byId = id => document.getElementById(id);
  const key = "archive.library.1";
  let state, available = true, current, timer, bar, dialog, percent, saveButton;
  const defaults = {mode:"parchment", leading:"1.7", width:"46", saved:[], marks:[], recent:[]};
  function load() {
    try {
      state = {...defaults, ...JSON.parse(localStorage.getItem(key))};
      for (const field of ["saved","marks","recent"]) {
        state[field] = state[field].filter(x => /^\/[\w./-]+(#read-[A-Z0-9]+)?$/.test(x.path)
          && !x.path.startsWith("//") && x.id && typeof x.title === "string");
      }
    } catch { state = {...defaults}; available = false; }
  }
  function store() {
    try { localStorage.setItem(key, JSON.stringify(state)); }
    catch { available = false; }
    if (!available && byId("storageNote")) byId("storageNote").textContent = "Storage unavailable. Changes may be lost when you leave.";
  }
  function style() {
    root.dataset.paper = state.mode;
    root.style.setProperty("--leading", state.leading);
    root.style.setProperty("--measure", state.width + "rem");
  }
  function el(tag, text, action) {
    const node = document.createElement(tag);
    node.textContent = text;
    if (typeof action === "string") node.setAttribute("href", action);
    if (typeof action === "function") node.addEventListener("click", action);
    return node;
  }
  const button = (text, fn) => el("button",text,fn);
  const link = (text, url) => el("a",text,url);
  const resume = x => link(x.title + " · " + Math.round(x.position*100) + "%", x.path + (x.path.includes("#") ? "~" : "#at-") + x.position);
  function shelf() {
    const list = byId("shelf");
    const last = state.recent[0];
    const home = byId("continue");
    if (home) {
      home.replaceChildren(link("My shelf", "/pages/shelf.html"));
      if (last) home.append(" · Continue reading ", resume(last));
    }
    if (!list) return;
    list.replaceChildren();
    for (const [field, heading] of [["recent","Continue reading · recent"],["saved","Saved readings"],["marks","Bookmarks"]]) {
      list.append(el("h2",heading));
      if (!state[field].length) list.append(el("p","Nothing here yet."));
      state[field].forEach((item,i) => {
        const row = el("div","");
        const target = field === "saved" ? state.recent.find(x => x.id === item.id) || item : item;
        const remove = button("Remove", () => {
          state[field].splice(i,1);
          store(); shelf(); list.focus();
        });
        remove.setAttribute("aria-label","Remove " + item.title + " from " + heading);
        row.append(resume(target),remove);
        list.append(row);
      });
    }
    list.append(button("Clear reading history, bookmarks and saves", () => {
      if (!confirm("Clear all reading history, bookmarks and saved titles on this device?")) return;
      state.recent=[]; state.saved=[]; state.marks=[]; store(); shelf();
    }));
  }
  function position() {
    const range = root.scrollHeight - innerHeight;
    return range > 0 ? +(scrollY/range).toFixed(6) : 0;
  }
  function remember() {
    if (!current) return;
    current.position = Math.max(0,Math.min(1,position()));
    percent.textContent = Math.round(current.position*100) + "%";
    state.recent = [{...current}, ...state.recent.filter(x => x.id !== current.id)].slice(0,25);
    store();
  }
  function close() {
    clearTimeout(timer);
    current = null;
    timer = null;
    bar?.remove(); dialog?.remove();
    root.classList.remove("reading");
    shelf();
  }
  function open(id,title,path,contents,source,at) {
    close();
    current = {id,title,path,position:0};
    root.classList.add("reading");
    style();
    bar = el("div","");
    bar.id = "readingBar";
    dialog = el("dialog","");
    dialog.id = "preferences";
    dialog.setAttribute("aria-label","Reading options");
    dialog.append(button("Done",()=>dialog.close()),el("h2","Reading options"));
    const size = el("output","");
    function resize(n) {
      readingSize.adjust(n);
      size.textContent = root.style.getPropertyValue("--reading-size").replace("rem","")*16+" px";
    }
    resize(0);
    dialog.append(el("strong","Text size"),button("Smaller",()=>resize(-2)),size,button("Larger",()=>resize(2)));
    function choices(field,label,values) {
      dialog.append(el("strong",label));
      for (const [name,value] of Object.entries(values)) {
        const b = button(name,()=>{
          state[field]=value; style(); store();
          dialog.querySelectorAll('[data-option="'+field+'"]').forEach(x=>x.setAttribute("aria-pressed",String(x===b)));
        });
        b.dataset.option=field;
        b.setAttribute("aria-pressed",String(state[field]===value));
        dialog.append(b);
      }
    }
    choices("mode","Page",{Light:"light",Parchment:"parchment",Dark:"dark"});
    choices("leading","Line spacing",{Compact:"1.4",Regular:"1.7",Loose:"2"});
    choices("width","Width on larger screens",{Narrow:"36",Regular:"46",Wide:"58"});
    if (contents) dialog.append(link("Contents & related reading",contents));
    if (source) dialog.append(link("Sources",source));
    dialog.addEventListener("click",e=>{if(e.target.closest("a"))dialog.close()});
    const note=el("p","Progress shows your place on this page. Saved locally in this browser only. No automatic sync across devices.");
    note.id="storageNote"; dialog.append(note);
    percent=el("span","0%");
    const saved=()=>state.saved.some(x=>x.id===id);
    saveButton=button(saved()?"Saved":"Save",()=>{
      if (saved()) state.saved=state.saved.filter(x=>x.id!==id);
      else state.saved.unshift({...current});
      saveButton.textContent=saved()?"Saved":"Save";
      saveButton.setAttribute("aria-pressed",String(saved()));
      store();
    });
    saveButton.setAttribute("aria-pressed",String(saved()));
    const mark=button("Bookmark",()=>{
      remember();
      state.marks.unshift({...current}); store();
      mark.textContent="Marked ✓";
      setTimeout(()=>mark.textContent="Bookmark",1600);
    });
    const options=button("Aa",()=>dialog.showModal());
    options.setAttribute("aria-label","Reading options");
    bar.append(options,percent,mark,saveButton,link("My shelf","/pages/shelf.html"));
    document.body.append(bar,dialog);
    const prior=state.recent.find(x=>x.id===id);
    if (prior && at==null && prior.position>0) {
      const go=resume(prior); go.textContent="Continue reading · "+Math.round(prior.position*100)+"%";
      dialog.prepend(go);
      if (document.body.dataset.kind==="Book") {
        const previous=go.cloneNode(true);
        previous.className="resumeLink";
        document.querySelector("article h1").after(previous);
      }
    }
    function restore() {
      if(current?.id!==id)return;
      if(at!=null) window.scrollTo({top:Number(at)*(root.scrollHeight-innerHeight),behavior:"instant"});
      if(at!=null || !prior || (path!==prior.path && !path.includes("#read-") && !path.endsWith("/"+id+".html"))) remember();
    }
    if(document.readyState==="complete") requestAnimationFrame(restore);
    else window.addEventListener("load",restore,{once:true});
    if(!available) note.textContent="Storage unavailable. Saving may fail.";
  }
  addEventListener("scroll",()=>{
    if(!current)return;
    clearTimeout(timer); timer=setTimeout(remember,150);
  },{passive:true});
  addEventListener("pagehide",()=>{if(timer && current && scrollY>0)remember()});
  addEventListener("pageshow",e=>{if(e.persisted){load();shelf();style()}});
  load();
  return {open,close,start(folders) {
    function init(){
      shelf();
      const folder=folders[location.pathname.split("/")[1]];
      const item=document.body.dataset;
      if(!folder && !item.work)return;
      const [id,title]=folder || [item.work,item.title];
      const base="/pages/"+id+".html";
      const contents=folder || item.kind==="Book" ? base+"#contents" : null;
      open(id,title,location.pathname,contents,contents?base+"#sources":"#reading-sources",location.hash.split("#at-")[1]);
      const body=document.querySelector(".book-nav") ? document.body : document.querySelector("article");
      if (body && !item.work) {
        const info=el("div","About "+Math.ceil(body.innerText.split(/\s+/).length/200)+" min · ");
        info.className="partInfo";
        info.append(link("Edition & sources",base+"#sources"));
        document.querySelector(".book-nav")?.after(info);
      }
      addEventListener("hashchange",()=>{
        if(location.hash.startsWith("#at-"))scrollTo(0,Number(location.hash.slice(4))*(root.scrollHeight-innerHeight));
      });
    }
    if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);
    else init();
  }};
})();
