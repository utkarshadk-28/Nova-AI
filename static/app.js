const $ = (id) => document.getElementById(id);
const api = async (url, options = {}) => {
  const response = await fetch(url, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Something went wrong.");
  return data;
};
function showView(id) {
  document.querySelectorAll(".view").forEach(v => v.classList.toggle("hidden", v.id !== id));
  document.querySelectorAll(".nav-item").forEach(b => b.classList.toggle("active", b.dataset.target === id));
  const titles = {overview:"Good to see you.",documents:"Your documents.",assistant:"Find what you need.",tasks:"Make progress."};
  $("page-title").textContent = titles[id] || "NOVA";
}
document.querySelectorAll("[data-target]").forEach(el => el.addEventListener("click", () => showView(el.dataset.target)));
async function refreshAnalytics() {
  const a = await api("/api/analytics");
  $("stat-docs").textContent = a.documents;
  $("stat-pending").textContent = a.pending_tasks;
  $("stat-completed").textContent = a.completed_tasks;
  $("doc-count").textContent = `${a.documents} files`;
}
async function loadDocuments() {
  const docs = await api("/api/documents");
  $("document-list").innerHTML = docs.length ? docs.map(d => `
    <div class="list-item"><span class="file-icon">▤</span><div><b>${escapeHtml(d.filename)}</b><div class="sub">${Number(d.characters).toLocaleString()} characters · ${new Date(d.uploaded_at).toLocaleDateString()}</div></div>
    <button class="delete" title="Delete document" data-delete-doc="${d.id}">×</button></div>`).join("") : '<p class="muted">Your library is empty. Upload a document to get started.</p>';
  document.querySelectorAll("[data-delete-doc]").forEach(b => b.addEventListener("click", async () => {
    try { await api(`/api/documents/${b.dataset.deleteDoc}`, {method:"DELETE"}); await loadDocuments(); await refreshAnalytics(); }
    catch(e) { alert(e.message); }
  }));
}
async function loadTasks() {
  const tasks = await api("/api/tasks");
  $("task-list").innerHTML = tasks.length ? tasks.map(t => `
    <div class="list-item"><input class="task-check" type="checkbox" data-toggle-task="${t.id}" ${t.done ? "checked" : ""}>
    <div class="${t.done ? "done-title" : ""}">${escapeHtml(t.title)}</div><button class="delete" data-delete-task="${t.id}" title="Delete task">×</button></div>`).join("") : '<p class="muted">No tasks yet. Add one small next step.</p>';
  document.querySelectorAll("[data-toggle-task]").forEach(b => b.addEventListener("change", async () => {
    await api(`/api/tasks/${b.dataset.toggleTask}`, {method:"PATCH"}); await loadTasks(); await refreshAnalytics();
  }));
  document.querySelectorAll("[data-delete-task]").forEach(b => b.addEventListener("click", async () => {
    await api(`/api/tasks/${b.dataset.deleteTask}`, {method:"DELETE"}); await loadTasks(); await refreshAnalytics();
  }));
}
$("file-input").addEventListener("change", async (event) => {
  const file = event.target.files[0]; if (!file) return;
  const form = new FormData(); form.append("file", file);
  $("upload-message").textContent = "Uploading and extracting text…";
  try {
    const result = await api("/api/documents", {method:"POST", body:form});
    $("upload-message").textContent = `Added ${result.filename} (${result.characters.toLocaleString()} characters).`;
    await loadDocuments(); await refreshAnalytics();
  } catch(e) { $("upload-message").textContent = e.message; }
  event.target.value = "";
});
$("ask-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const button = event.submitter; button.disabled = true; button.textContent = "Searching…";
  try {
    const result = await api("/api/ask", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({question:$("question").value})});
    $("answer-area").innerHTML = `<p class="muted">${escapeHtml(result.answer)}</p>` + result.sources.map(s => `
      <article class="source-card"><b>${escapeHtml(s.filename)}</b><p>${escapeHtml(s.excerpt)}</p><small>${s.matches} keyword matches · document #${s.document_id}</small></article>`).join("");
  } catch(e) { $("answer-area").textContent = e.message; }
  finally { button.disabled = false; button.innerHTML = 'Find answers <span>↗</span>'; }
});
$("task-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await api("/api/tasks", {method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({title:$("task-title").value})});
    $("task-title").value = ""; await loadTasks(); await refreshAnalytics();
  } catch(e) { alert(e.message); }
});
function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
}
Promise.all([refreshAnalytics(), loadDocuments(), loadTasks()]).catch(e => console.error(e));
