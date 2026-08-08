const API_BASE = "";

const el = (id) => document.getElementById(id);

const meetingsGrid = el("meetingsGrid");
const emptyState = el("emptyState");
const statMeetings = el("statMeetings");
const statActionItems = el("statActionItems");
const statWords = el("statWords");
const statLatest = el("statLatest");

const dropzone = el("dropzone");
const fileInput = el("fileInput");
const uploadStatus = el("uploadStatus");
const uploadStatusText = el("uploadStatusText");

const modalOverlay = el("modalOverlay");
const modalTitle = el("modalTitle");
const modalSummary = el("modalSummary");
const modalActionItems = el("modalActionItems");
const modalTranscript = el("modalTranscript");
const modalClose = el("modalClose");

let meetingsCache = [];

function formatDate(iso) {
  const d = new Date(iso);
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" }) +
    " · " + d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit" });
}

async function fetchMeetings() {
  const res = await fetch(`${API_BASE}/meetings`);
  if (!res.ok) throw new Error("Failed to load meetings");
  meetingsCache = await res.json();
  renderMeetings();
  renderStats();
}

function renderStats() {
  statMeetings.textContent = meetingsCache.length;

  const approxWords = meetingsCache.reduce(
    (sum, m) => sum + (m.summary ? m.summary.split(/\s+/).length * 6 : 0),
    0
  );
  statWords.textContent = approxWords > 999 ? `${(approxWords / 1000).toFixed(1)}k` : approxWords;

  if (meetingsCache.length > 0) {
    statLatest.textContent = formatDate(meetingsCache[0].created_at);
  } else {
    statLatest.textContent = "—";
  }
}

async function renderMeetings() {
  meetingsGrid.innerHTML = "";

  if (meetingsCache.length === 0) {
    meetingsGrid.appendChild(emptyState);
    emptyState.classList.remove("hidden");
    return;
  }

  let totalActionItems = 0;

  for (const meeting of meetingsCache) {
    const card = document.createElement("div");
    card.className = "meeting-card";
    card.innerHTML = `
      <div class="meeting-card-title">${escapeHtml(meeting.filename)}</div>
      <div class="meeting-card-date">${formatDate(meeting.created_at)}</div>
      <div class="meeting-card-summary">${escapeHtml(meeting.summary)}</div>
    `;
    card.addEventListener("click", () => openMeeting(meeting.id));
    meetingsGrid.appendChild(card);
  }

  // Count action items across all meetings for the stat tile (needs detail fetches, done lazily/cached)
  statActionItems.textContent = window.__actionItemCountCache ?? "…";
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str ?? "";
  return div.innerHTML;
}

async function openMeeting(id) {
  const res = await fetch(`${API_BASE}/meetings/${id}`);
  if (!res.ok) return;
  const meeting = await res.json();

  modalTitle.textContent = meeting.filename;
  modalSummary.textContent = meeting.summary || "No summary available.";
  modalTranscript.textContent = meeting.transcript || "";

  modalActionItems.innerHTML = "";
  if (!meeting.action_items || meeting.action_items.length === 0) {
    modalActionItems.innerHTML = `<div class="action-items-empty">No action items detected.</div>`;
  } else {
    for (const item of meeting.action_items) {
      const row = document.createElement("div");
      row.className = "action-item";
      row.innerHTML = `
        <span class="action-item-task">${escapeHtml(item.task)}</span>
        ${item.owner ? `<span class="action-item-owner">${escapeHtml(item.owner)}</span>` : ""}
        ${item.deadline ? `<span class="action-item-deadline">${escapeHtml(item.deadline)}</span>` : ""}
      `;
      modalActionItems.appendChild(row);
    }
  }

  modalOverlay.classList.remove("hidden");
}

modalClose.addEventListener("click", () => modalOverlay.classList.add("hidden"));
modalOverlay.addEventListener("click", (e) => {
  if (e.target === modalOverlay) modalOverlay.classList.add("hidden");
});

async function computeActionItemTotal() {
  let total = 0;
  for (const m of meetingsCache) {
    try {
      const res = await fetch(`${API_BASE}/meetings/${m.id}`);
      if (res.ok) {
        const full = await res.json();
        total += full.action_items?.length ?? 0;
      }
    } catch (_) {}
  }
  window.__actionItemCountCache = total;
  statActionItems.textContent = total;
}

async function uploadFile(file) {
  const allowed = [".mp3", ".wav", ".m4a", ".mp4", ".webm"];
  const lower = file.name.toLowerCase();
  if (!allowed.some((ext) => lower.endsWith(ext))) {
    alert(`Unsupported file type. Allowed: ${allowed.join(", ")}`);
    return;
  }

  uploadStatus.classList.remove("hidden");
  uploadStatusText.textContent = "Transcribing audio with Whisper…";
  dropzone.classList.add("hidden");

  const timeline = setTimeout(() => {
    uploadStatusText.textContent = "Summarizing with local LLM (first run can take ~30-40s)…";
  }, 4000);

  const formData = new FormData();
  formData.append("file", file);

  try {
    const res = await fetch(`${API_BASE}/meetings/upload`, {
      method: "POST",
      body: formData,
    });

    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || "Upload failed");
    }

    await fetchMeetings();
    computeActionItemTotal();
  } catch (e) {
    alert(`Upload failed: ${e.message}`);
  } finally {
    clearTimeout(timeline);
    uploadStatus.classList.add("hidden");
    dropzone.classList.remove("hidden");
    fileInput.value = "";
  }
}

dropzone.addEventListener("click", () => fileInput.click());
fileInput.addEventListener("change", () => {
  if (fileInput.files[0]) uploadFile(fileInput.files[0]);
});

["dragenter", "dragover"].forEach((evt) =>
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.classList.add("dragover");
  })
);
["dragleave", "drop"].forEach((evt) =>
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.classList.remove("dragover");
  })
);
dropzone.addEventListener("drop", (e) => {
  const file = e.dataTransfer.files[0];
  if (file) uploadFile(file);
});

el("openUploadBtn").addEventListener("click", () => {
  document.getElementById("uploadPanel").scrollIntoView({ behavior: "smooth" });
  fileInput.click();
});

el("refreshBtn").addEventListener("click", () => {
  fetchMeetings().then(computeActionItemTotal);
});

// Initial load
fetchMeetings().then(computeActionItemTotal);
