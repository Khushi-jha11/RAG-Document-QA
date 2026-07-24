const dropzone = document.getElementById("dropzone");
const docFile = document.getElementById("doc-file");
const dropzoneText = document.getElementById("dropzone-text");
const uploadStatus = document.getElementById("upload-status");
const catalog = document.getElementById("catalog");
const clearBtn = document.getElementById("clear-btn");

const chatLog = document.getElementById("chat-log");
const chatEmpty = document.getElementById("chat-empty");
const askForm = document.getElementById("ask-form");
const questionInput = document.getElementById("question-input");
const askBtn = document.getElementById("ask-btn");

// --- Drag & drop -----------------------------------------------------------
["dragenter", "dragover"].forEach((evt) =>
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.classList.add("drag-over");
  })
);
["dragleave", "drop"].forEach((evt) =>
  dropzone.addEventListener(evt, (e) => {
    e.preventDefault();
    dropzone.classList.remove("drag-over");
  })
);
dropzone.addEventListener("drop", (e) => {
  if (e.dataTransfer.files.length) {
    docFile.files = e.dataTransfer.files;
    handleUpload();
  }
});
docFile.addEventListener("change", handleUpload);

// --- Upload ------------------------------------------------------------------
async function handleUpload() {
  if (!docFile.files.length) return;
  const file = docFile.files[0];
  dropzoneText.textContent = file.name;

  const formData = new FormData();
  formData.append("document", file);

  showUploadStatus(`Indexing "${file.name}"…`, null);

  try {
    const res = await fetch("/api/upload", { method: "POST", body: formData });
    const data = await res.json();

    if (!res.ok) {
      showUploadStatus(data.error || "Upload failed.", "err");
      return;
    }

    showUploadStatus(data.message, "ok");
    renderCatalog(data.documents);
  } catch (err) {
    showUploadStatus("Could not reach the server.", "err");
  } finally {
    dropzoneText.textContent = "Click to add a document, or drag one here";
    docFile.value = "";
  }
}

function showUploadStatus(text, kind) {
  uploadStatus.hidden = false;
  uploadStatus.textContent = text;
  uploadStatus.className = "upload-status" + (kind ? " " + kind : "");
}

function renderCatalog(documents) {
  catalog.innerHTML = "";
  if (!documents || documents.length === 0) {
    const p = document.createElement("p");
    p.className = "catalog-empty";
    p.textContent = "No documents yet. The shelves are empty.";
    catalog.appendChild(p);
    return;
  }
  documents.forEach((doc) => {
    const card = document.createElement("div");
    card.className = "catalog-card";
    card.innerHTML = `
      <span class="catalog-title">${escapeHtml(doc.name)}</span>
      <span class="catalog-meta mono">${doc.chunks} chunks</span>
    `;
    catalog.appendChild(card);
  });
}

// --- Clear library -----------------------------------------------------------
clearBtn.addEventListener("click", async () => {
  if (!confirm("Clear all indexed documents? This can't be undone.")) return;
  try {
    const res = await fetch("/api/clear", { method: "POST" });
    const data = await res.json();
    renderCatalog(data.documents);
    showUploadStatus(data.message, "ok");
  } catch (err) {
    showUploadStatus("Could not reach the server.", "err");
  }
});

// --- Chat ----------------------------------------------------------------------
askForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const question = questionInput.value.trim();
  if (!question) return;

  chatEmpty.hidden = true;
  appendMessage("user", question);
  questionInput.value = "";
  askBtn.disabled = true;

  const thinkingEl = appendMessage("assistant", "Reading through the stacks…", true);

  try {
    const res = await fetch("/api/ask", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ question }),
    });
    const data = await res.json();

    thinkingEl.remove();

    if (!res.ok) {
      appendMessage("assistant", data.error || "Something went wrong.");
    } else {
      appendMessage("assistant", data.answer, false, data.sources);
    }
  } catch (err) {
    thinkingEl.remove();
    appendMessage("assistant", "Could not reach the server.");
  }

  askBtn.disabled = false;
  questionInput.focus();
});

function appendMessage(role, text, isPlaceholder = false, sources = null) {
  const wrapper = document.createElement("div");
  wrapper.className = `message ${role}`;

  const roleLabel = document.createElement("span");
  roleLabel.className = "message-role";
  roleLabel.textContent = role === "user" ? "You" : "Assistant";

  const body = document.createElement("div");
  body.className = "message-body";
  body.textContent = text;

  wrapper.appendChild(roleLabel);
  wrapper.appendChild(body);

  if (sources && sources.length > 0) {
    const sourcesEl = document.createElement("div");
    sourcesEl.className = "sources";
    sources.forEach((s) => {
      const card = document.createElement("div");
      card.className = "source-card";
      card.innerHTML = `
        <span class="source-meta"><span class="source-tag">[${s.label}]</span>${escapeHtml(s.source)} &middot; chunk ${s.chunk_index}</span>
        <span class="source-excerpt">${escapeHtml(s.excerpt)}</span>
      `;
      sourcesEl.appendChild(card);
    });
    wrapper.appendChild(sourcesEl);
  }

  chatLog.appendChild(wrapper);
  chatLog.scrollTop = chatLog.scrollHeight;
  return wrapper;
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}
