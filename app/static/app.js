const state = {
  config: null,
  analytics: null,
  papers: [],
  selectedTopic: "",
  selectedPaperId: null,
  currentView: "dashboard",
};

const els = {
  topicList: document.querySelector("#topicList"),
  topicFilter: document.querySelector("#topicFilter"),
  syncButton: document.querySelector("#syncButton"),
  syncStatus: document.querySelector("#syncStatus"),
  searchInput: document.querySelector("#searchInput"),
  searchButton: document.querySelector("#searchButton"),
  paperList: document.querySelector("#paperList"),
  paperDetail: document.querySelector("#paperDetail"),
  freshPapers: document.querySelector("#freshPapers"),
  totalPapers: document.querySelector("#totalPapers"),
  topicCount: document.querySelector("#topicCount"),
  topCategory: document.querySelector("#topCategory"),
  lastSync: document.querySelector("#lastSync"),
  topicBars: document.querySelector("#topicBars"),
  categoryBars: document.querySelector("#categoryBars"),
  trendTags: document.querySelector("#trendTags"),
  syncHistory: document.querySelector("#syncHistory"),
  researchMap: document.querySelector("#researchMap"),
  viewTitle: document.querySelector("#viewTitle"),
};

async function api(path, options = {}) {
  const response = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) {
    const body = await response.text();
    throw new Error(body || response.statusText);
  }
  return response.json();
}

function formatDate(value) {
  if (!value) return "--";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

function truncate(value, length = 220) {
  if (!value) return "";
  return value.length > length ? `${value.slice(0, length).trim()}...` : value;
}

function escapeHtml(value) {
  return String(value || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function setView(view) {
  state.currentView = view;
  document.querySelectorAll(".view").forEach((node) => node.classList.remove("active"));
  document.querySelector(`#${view}View`).classList.add("active");
  document.querySelectorAll(".nav-item").forEach((node) => {
    node.classList.toggle("active", node.dataset.view === view);
  });
  els.viewTitle.textContent = view.charAt(0).toUpperCase() + view.slice(1);
}

function renderTopics() {
  const topics = state.config?.topics || [];
  els.topicList.innerHTML = [
    `<button class="topic-pill ${state.selectedTopic === "" ? "active" : ""}" data-topic="">All topics</button>`,
    ...topics.map(
      (topic) =>
        `<button class="topic-pill ${state.selectedTopic === topic ? "active" : ""}" data-topic="${escapeHtml(
          topic
        )}">${escapeHtml(topic)}</button>`
    ),
  ].join("");

  els.topicFilter.innerHTML = [
    `<option value="">All topics</option>`,
    ...topics.map((topic) => `<option value="${escapeHtml(topic)}">${escapeHtml(topic)}</option>`),
  ].join("");
  els.topicFilter.value = state.selectedTopic;
}

function renderPaperCard(paper, compact = false) {
  const authors = paper.authors?.slice(0, 3).join(", ") || "Unknown authors";
  const categories = (paper.categories || [])
    .slice(0, compact ? 1 : 3)
    .map((category) => `<span class="chip category">${escapeHtml(category)}</span>`)
    .join("");
  return `
    <article class="paper-card" data-paper-id="${paper.id}">
      <h4>${escapeHtml(paper.title)}</h4>
      <p>${escapeHtml(compact ? truncate(paper.abstract, 150) : truncate(paper.abstract))}</p>
      <div class="chip-row">
        <span class="chip topic">${escapeHtml(paper.topic)}</span>
        ${categories}
        <span class="chip">${escapeHtml(formatDate(paper.updated_at))}</span>
      </div>
      <p class="authors">${escapeHtml(authors)}</p>
    </article>
  `;
}

function renderPapers() {
  if (!state.papers.length) {
    els.paperList.innerHTML = `<div class="empty-state">No papers found yet. Run a sync to fetch the latest research.</div>`;
    return;
  }
  els.paperList.innerHTML = state.papers.map((paper) => renderPaperCard(paper)).join("");
}

function renderDashboard() {
  const analytics = state.analytics || {};
  const categories = analytics.categories || [];
  const syncRuns = analytics.sync_runs || [];
  els.totalPapers.textContent = analytics.total_papers || 0;
  els.topicCount.textContent = state.config?.topics?.length || 0;
  els.topCategory.textContent = categories[0]?.category || "--";
  els.lastSync.textContent = syncRuns[0]?.finished_at ? formatDate(syncRuns[0].finished_at) : "--";

  els.freshPapers.innerHTML = (analytics.latest_papers || []).length
    ? analytics.latest_papers.map((paper) => renderPaperCard(paper, true)).join("")
    : `<div class="empty-state">Fresh papers will appear after the first sync.</div>`;

  renderBars(els.topicBars, analytics.by_topic || [], "topic");
  renderBars(els.categoryBars, categories, "category");
  renderTrendTags();
  renderSyncHistory();
  renderResearchMap();
}

function renderBars(container, rows, labelKey) {
  if (!rows.length) {
    container.innerHTML = `<div class="empty-state">No data yet.</div>`;
    return;
  }
  const max = Math.max(...rows.map((row) => row.count), 1);
  container.innerHTML = rows
    .map((row) => {
      const label = row[labelKey];
      const width = Math.max((row.count / max) * 100, 4);
      return `
        <div class="bar-item">
          <div class="bar-label"><span>${escapeHtml(label)}</span><strong>${row.count}</strong></div>
          <div class="bar-track"><div class="bar-fill" style="width: ${width}%"></div></div>
        </div>
      `;
    })
    .join("");
}

function renderTrendTags() {
  const terms = state.analytics?.trending_terms || [];
  els.trendTags.innerHTML = terms.length
    ? terms
        .map((item) => `<span class="trend-tag">${escapeHtml(item.term)} ${escapeHtml(item.count)}</span>`)
        .join("")
    : `<div class="empty-state">Trend signals will appear after papers are synced.</div>`;
}

function renderSyncHistory() {
  const runs = state.analytics?.sync_runs || [];
  els.syncHistory.innerHTML = runs.length
    ? runs
        .map(
          (run) => `
            <div class="sync-row">
              <span>${escapeHtml(formatDate(run.started_at))}</span>
              <span>${escapeHtml(run.message || "No message")}</span>
              <span class="status ${escapeHtml(run.status)}">${escapeHtml(run.status)}</span>
            </div>
          `
        )
        .join("")
    : `<div class="empty-state">No sync runs recorded yet.</div>`;
}

function renderResearchMap() {
  const rows = state.analytics?.by_topic || [];
  if (!rows.length) {
    els.researchMap.innerHTML = `<div class="empty-state">Research map builds from synced topics.</div>`;
    return;
  }
  const positions = [
    [8, 12],
    [58, 18],
    [34, 46],
    [14, 62],
    [68, 60],
    [42, 10],
  ];
  els.researchMap.innerHTML = rows
    .slice(0, 6)
    .map((row, index) => {
      const [left, top] = positions[index % positions.length];
      return `
        <div class="map-node" style="left:${left}%; top:${top}%">
          <span>${escapeHtml(row.topic)}</span>
          <strong>${row.count}</strong>
        </div>
      `;
    })
    .join("");
}

async function selectPaper(id) {
  state.selectedPaperId = id;
  const [paper, related] = await Promise.all([
    api(`/api/papers/${id}`),
    api(`/api/papers/${id}/related`),
  ]);
  renderPaperDetail(paper, related);
}

function renderPaperDetail(paper, related) {
  const insights = paper.insights || {};
  const list = (items) =>
    items?.length
      ? `<ul>${items.map((item) => `<li>${escapeHtml(item)}</li>`).join("")}</ul>`
      : `<p class="muted">No signal detected in the abstract.</p>`;
  const terms = (insights.key_terms || [])
    .map((item) => `<span class="chip">${escapeHtml(item.term)}</span>`)
    .join("");
  const relatedHtml = related.length
    ? related.map((item) => renderPaperCard(item, true)).join("")
    : `<div class="empty-state">No related papers found in the local corpus yet.</div>`;

  els.paperDetail.innerHTML = `
    <h3 class="detail-title">${escapeHtml(paper.title)}</h3>
    <div class="chip-row">
      <span class="chip topic">${escapeHtml(paper.topic)}</span>
      ${(paper.categories || []).map((category) => `<span class="chip category">${escapeHtml(category)}</span>`).join("")}
      <span class="chip">Updated ${escapeHtml(formatDate(paper.updated_at))}</span>
    </div>
    <div class="link-row">
      <a href="${escapeHtml(paper.arxiv_url)}" target="_blank" rel="noreferrer">arXiv</a>
      <a href="${escapeHtml(paper.pdf_url)}" target="_blank" rel="noreferrer">PDF</a>
    </div>
    <p class="detail-abstract">${escapeHtml(paper.abstract)}</p>
    <div class="detail-grid">
      <section class="insight-block">
        <h4>Generated brief</h4>
        <p>${escapeHtml(insights.summary || "")}</p>
      </section>
      <section class="insight-block">
        <h4>Key claims</h4>
        ${list(insights.claims)}
      </section>
      <section class="insight-block">
        <h4>Method signals</h4>
        <div class="chip-row">${
          insights.method_signals?.length
            ? insights.method_signals.map((item) => `<span class="chip">${escapeHtml(item)}</span>`).join("")
            : `<span class="chip">No method keyword detected</span>`
        }</div>
      </section>
      <section class="insight-block">
        <h4>Limitations</h4>
        ${list(insights.limitations)}
      </section>
      <section class="insight-block">
        <h4>Key terms</h4>
        <div class="chip-row">${terms}</div>
      </section>
      <section class="insight-block">
        <h4>Related papers</h4>
        <div class="paper-list compact">${relatedHtml}</div>
      </section>
    </div>
  `;
}

async function loadPapers() {
  const params = new URLSearchParams();
  const query = els.searchInput.value.trim();
  if (query) params.set("q", query);
  if (state.selectedTopic) params.set("topic", state.selectedTopic);
  params.set("limit", "60");
  state.papers = await api(`/api/papers?${params.toString()}`);
  renderPapers();
}

async function loadAll() {
  const [config, analytics] = await Promise.all([api("/api/config"), api("/api/analytics")]);
  state.config = config;
  state.analytics = analytics;
  renderTopics();
  renderDashboard();
  await loadPapers();
}

async function syncLatest() {
  els.syncButton.disabled = true;
  els.syncStatus.textContent = "Syncing latest papers...";
  try {
    const result = await api("/api/sync", { method: "POST" });
    els.syncStatus.textContent = result.message;
    await loadAll();
  } catch (error) {
    els.syncStatus.textContent = "Sync failed. Check the server logs.";
  } finally {
    els.syncButton.disabled = false;
  }
}

document.addEventListener("click", (event) => {
  const nav = event.target.closest("[data-view]");
  if (nav) setView(nav.dataset.view);

  const viewTarget = event.target.closest("[data-view-target]");
  if (viewTarget) setView(viewTarget.dataset.viewTarget);

  const topicButton = event.target.closest("[data-topic]");
  if (topicButton) {
    state.selectedTopic = topicButton.dataset.topic;
    renderTopics();
    loadPapers();
  }

  const paperCard = event.target.closest("[data-paper-id]");
  if (paperCard) {
    setView("library");
    selectPaper(paperCard.dataset.paperId);
  }
});

els.topicFilter.addEventListener("change", () => {
  state.selectedTopic = els.topicFilter.value;
  renderTopics();
  loadPapers();
});

els.searchButton.addEventListener("click", loadPapers);
els.searchInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter") loadPapers();
});
els.syncButton.addEventListener("click", syncLatest);

loadAll().catch((error) => {
  document.body.innerHTML = `<main class="empty-state">Unable to load the app: ${escapeHtml(error.message)}</main>`;
});
