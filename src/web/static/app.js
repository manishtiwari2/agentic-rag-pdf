"use strict";

const csrf = document.querySelector('meta[name="csrf-token"]').content;
const csrfHeaders = { "X-CSRF-Token": csrf };
const jsonHeaders = { ...csrfHeaders, "Content-Type": "application/json" };

function showError(node, message = "") {
  node.textContent = message;
  node.hidden = !message;
}

async function responseError(response, fallback) {
  try {
    const body = await response.json();
    return body.error?.message || fallback;
  } catch {
    return fallback;
  }
}

function refresh(name) {
  window.htmx.trigger(document.body, name);
}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

function icon(name) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  const use = document.createElementNS(ns, "use");
  svg.setAttribute("class", "icon");
  svg.setAttribute("aria-hidden", "true");
  use.setAttribute("href", "#i-" + name);
  svg.append(use);
  return svg;
}

const account = document.querySelector("#account-form");
account?.addEventListener("submit", async (event) => {
  event.preventDefault();
  const error = account.querySelector("[data-error]");
  const button = account.querySelector("button");
  const credentials = JSON.stringify(Object.fromEntries(new FormData(account)));
  showError(error);
  button.disabled = true;
  try {
    if (account.dataset.action === "register") {
      const result = await fetch("/auth/register", { method: "POST", headers: jsonHeaders, body: credentials });
      if (!result.ok) throw new Error(await responseError(result, "Could not create the account."));
    }
    const result = await fetch("/auth/login", { method: "POST", headers: jsonHeaders, body: credentials });
    if (!result.ok) throw new Error(await responseError(result, "Could not sign in."));
    location.assign("/library");
  } catch (failure) {
    showError(error, failure.message);
    button.disabled = false;
  }
});

document.querySelector("[data-logout]")?.addEventListener("click", async () => {
  try {
    const result = await fetch("/auth/logout", { method: "POST", headers: csrfHeaders });
    if (result.ok || result.status === 401) {
      location.assign("/login");
      return;
    }
    throw new Error(await responseError(result, "Could not sign out."));
  } catch (failure) {
    showError(document.querySelector("#session-error"), failure.message);
  }
});

function uploadPdf(file, params, onProgress, onDone) {
  const request = new XMLHttpRequest();
  request.open("POST", "/documents?" + params);
  request.setRequestHeader("Content-Type", "application/pdf");
  request.setRequestHeader("X-CSRF-Token", csrf);
  request.responseType = "json";
  request.upload.onprogress = (transfer) => {
    if (transfer.lengthComputable) onProgress(100 * transfer.loaded / transfer.total);
  };
  request.onloadend = () => onDone(request);
  request.send(file);
}

const upload = document.querySelector("#upload-form");
const dropzone = document.querySelector("[data-dropzone]");
const fileName = document.querySelector("[data-file-name]");
const showFileName = () => {
  if (fileName) fileName.textContent = upload.elements.pdf.files[0]?.name || "";
};
upload?.elements.pdf.addEventListener("change", showFileName);
dropzone?.addEventListener("dragover", (event) => {
  event.preventDefault();
  dropzone.classList.add("dragover");
});
dropzone?.addEventListener("dragleave", () => dropzone.classList.remove("dragover"));
dropzone?.addEventListener("drop", (event) => {
  event.preventDefault();
  dropzone.classList.remove("dragover");
  if (!event.dataTransfer.files.length) return;
  upload.elements.pdf.files = event.dataTransfer.files;
  showFileName();
});
upload?.addEventListener("submit", (event) => {
  event.preventDefault();
  const file = upload.elements.pdf.files[0];
  const error = upload.querySelector("[data-error]");
  const status = document.querySelector("#upload-status");
  const progress = document.querySelector("#upload-progress");
  const button = upload.querySelector("button");
  showError(error);
  status.textContent = "";
  if (!file) return;
  if (file.size > Number(upload.dataset.limit) * 1024 ** 2) {
    progress.hidden = true;
    showError(error, "This PDF exceeds the upload size limit.");
    return;
  }
  const params = new URLSearchParams({ filename: file.name });
  for (const key of ["document_id", "version"]) {
    const value = upload.elements[key].value.trim();
    if (value) params.set(key, value);
  }
  button.disabled = true;
  progress.hidden = false;
  progress.value = 0;
  status.textContent = "Uploading…";
  uploadPdf(file, params, (percent) => { progress.value = percent; }, (request) => {
    button.disabled = false;
    progress.hidden = true;
    status.textContent = "";
    if (request.status === 202) {
      upload.reset();
      showFileName();
      status.textContent = "Upload received. Track indexing under Recent uploads.";
      refresh("uploadChanged");
    } else if (request.status === 401) {
      location.assign("/login");
    } else {
      showError(error, request.response?.error?.message || "Could not upload the PDF.");
    }
  });
});

let completed = document.querySelector("#uploads")?.dataset.completed;
document.body.addEventListener("htmx:afterSwap", (event) => {
  if (event.detail.target.id !== "uploads") return;
  const current = document.querySelector("#uploads")?.dataset.completed;
  if (current !== completed) {
    completed = current;
    refresh("libraryChanged");
  }
});

document.body.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-retry]");
  if (!button) return;
  const error = document.querySelector("#upload-form [data-error]");
  showError(error);
  button.disabled = true;
  try {
    const result = await fetch("/jobs/" + encodeURIComponent(button.dataset.retry) + "/retry", {
      method: "POST", headers: csrfHeaders,
    });
    if (result.status === 401) {
      location.assign("/login");
      return;
    }
    if (!result.ok) throw new Error(await responseError(result, "Could not retry the upload."));
  } catch (failure) {
    showError(error, failure.message);
  }
  refresh("uploadChanged");
});

const deleteDialog = document.querySelector("#delete-dialog");
document.body.addEventListener("click", (event) => {
  const button = event.target.closest("[data-delete]");
  if (!button || !deleteDialog) return;
  deleteDialog.dataset.documentId = button.dataset.delete;
  document.querySelector("#delete-name").textContent = button.dataset.name;
  deleteDialog.returnValue = "";
  deleteDialog.showModal();
});
deleteDialog?.addEventListener("close", async () => {
  if (deleteDialog.returnValue !== "delete") return;
  const error = document.querySelector("#document-error");
  showError(error);
  try {
    const result = await fetch("/documents/" + encodeURIComponent(deleteDialog.dataset.documentId), {
      method: "DELETE", headers: csrfHeaders,
    });
    if (result.status === 401) {
      location.assign("/login");
      return;
    }
    if (!result.ok) throw new Error(await responseError(result, "Could not delete the document."));
    refresh("libraryChanged");
    refresh("uploadChanged");
  } catch (failure) {
    showError(error, failure.message);
  }
});

const MARKER = "\\[(C\\d+(?:\\s*,\\s*C\\d+)*)\\]";
const INLINE = new RegExp("\\*\\*(.+?)\\*\\*|" + MARKER, "g");
const TAIL_MARKERS = new RegExp("\\s*((?:" + MARKER + "[\\s.]*)+)$");
const LABEL = /^([A-Za-z][^:.!?*[\]]{0,40}):\s+(\S.*)$/;
const BULLET = /^[-*•]\s+(.*)$/;
const NUMBERED = /^\d+[.)]\s+(.*)$/;

function appendChips(parent, ids, links) {
  for (const id of ids) {
    const href = links.get(id);
    if (!href) {
      parent.append("[" + id + "]");
      continue;
    }
    const chip = document.createElement("a");
    chip.className = "chip";
    chip.href = href;
    chip.target = "_blank";
    chip.rel = "noopener";
    chip.textContent = id;
    chip.setAttribute("aria-label", "Open source " + id);
    parent.append(chip);
  }
}

function appendInline(parent, text, links) {
  let last = 0;
  for (const match of text.matchAll(INLINE)) {
    parent.append(text.slice(last, match.index));
    if (match[1] !== undefined) {
      const strong = document.createElement("strong");
      strong.textContent = match[1];
      parent.append(strong);
    } else {
      appendChips(parent, match[2].match(/C\d+/g), links);
    }
    last = match.index + match[0].length;
  }
  parent.append(text.slice(last));
}

function appendLine(parent, line, links) {
  const label = LABEL.exec(line);
  if (!label) return appendInline(parent, line, links);
  const strong = document.createElement("strong");
  strong.textContent = label[1] + ":";
  parent.append(strong, " ");
  appendInline(parent, label[2], links);
}

function sharedMarkers(lines) {
  const tails = lines.map((line) => TAIL_MARKERS.exec(line));
  if (lines.length < 2 || tails.some((tail) => !tail)) return null;
  const ids = tails.map((tail) => tail[1].match(/C\d+/g).join(","));
  return ids.every((id) => id === ids[0]) ? { ids: ids[0].split(","), tails } : null;
}

function renderBlock(target, block, links) {
  let lines = block.split("\n").map((line) => line.trim()).filter(Boolean);
  const shared = sharedMarkers(lines);
  if (shared) lines = lines.map((line, index) => line.slice(0, shared.tails[index].index));
  let list = null, paragraph = null;
  for (const line of lines) {
    const bullet = BULLET.exec(line), numbered = NUMBERED.exec(line);
    if (bullet || numbered) {
      const tag = bullet ? "ul" : "ol";
      if (list?.tagName.toLowerCase() !== tag) {
        list = document.createElement(tag);
        target.append(list);
      }
      paragraph = null;
      const item = document.createElement("li");
      appendLine(item, (bullet || numbered)[1], links);
      list.append(item);
    } else {
      list = null;
      if (paragraph) paragraph.append(document.createElement("br"));
      else {
        paragraph = document.createElement("p");
        target.append(paragraph);
      }
      appendLine(paragraph, line, links);
    }
  }
  if (!shared) return;
  if (!paragraph) {
    paragraph = document.createElement("p");
    target.append(paragraph);
  }
  paragraph.append(" ");
  appendChips(paragraph, shared.ids, links);
}

function renderAnswer(target, text, links) {
  target.dataset.raw = text;
  target.classList.add("rendered");
  target.replaceChildren();
  for (const block of text.replace(/\r\n/g, "\n").trim().split(/\n\s*\n/)) renderBlock(target, block, links);
}

function markerLinks(article) {
  const links = new Map();
  for (const anchor of article.querySelectorAll(".citations a[data-marker]")) {
    const id = "C" + anchor.dataset.marker.replace(/\D/g, "");
    if (!links.has(id)) links.set(id, anchor.getAttribute("href"));
  }
  return links;
}

function addMessage(container, role, text) {
  const article = document.createElement("article");
  article.className = "message message-" + role;
  const content = document.createElement(role === "user" ? "p" : "div");
  content.className = "message-text";
  if (role === "user") {
    content.textContent = text;
    article.append(content);
  } else {
    const label = document.createElement("p");
    label.className = "msg-label";
    label.textContent = "local-agent-pdf";
    article.append(label, content);
  }
  container.append(article);
  return { article, content };
}

function typingIndicator() {
  const node = document.createElement("span");
  node.className = "typing";
  const note = document.createElement("span");
  note.textContent = "Checking sources…";
  node.append(document.createElement("i"), document.createElement("i"), document.createElement("i"), note);
  return node;
}

function citationLinks(citations) {
  const links = document.createElement("div");
  links.className = "citations";
  links.setAttribute("aria-label", "Source pages");
  for (const citation of citations) {
    const version = encodeURIComponent(citation.document_id);
    const chunk = encodeURIComponent(citation.chunk_id);
    for (const page of citation.pages) {
      if (!Number.isInteger(page) || page < 1) continue;
      const link = document.createElement("a");
      link.className = "chip";
      link.href = "/citations/" + version + "/" + chunk + "/pages/" + page;
      link.dataset.marker = citation.marker;
      link.textContent = "[" + citation.marker + "] Page " + page;
      link.target = "_blank";
      link.rel = "noopener";
      links.append(link);
    }
  }
  return links;
}

function iconButton(name, label) {
  const button = document.createElement("button");
  button.type = "button";
  button.className = "icon-button";
  button.setAttribute("aria-label", label);
  button.append(icon(name));
  return button;
}

function answerActions(requestId) {
  const row = document.createElement("div");
  row.className = "actions-row";
  const copy = iconButton("copy", "Copy answer");
  copy.dataset.copy = "";
  const copied = document.createElement("span");
  copied.className = "copy-label";
  copied.setAttribute("aria-hidden", "true");
  copy.append(copied);
  row.append(copy);
  const group = document.createElement("div");
  group.className = "feedback";
  group.setAttribute("role", "group");
  group.setAttribute("aria-label", "Rate this answer");
  group.dataset.requestId = requestId;
  for (const [rating, name, label] of [["up", "up", "Helpful"], ["down", "down", "Not helpful"]]) {
    const button = iconButton(name, label);
    button.dataset.rating = rating;
    button.setAttribute("aria-pressed", "false");
    group.append(button);
  }
  row.append(group);
  return row;
}

const messages = document.querySelector("#messages");
for (const node of messages?.querySelectorAll("[data-render]") ?? []) {
  renderAnswer(node, node.textContent, markerLinks(node.closest("article")));
}
if (messages) messages.scrollTop = messages.scrollHeight;

messages?.addEventListener("click", async (event) => {
  const copy = event.target.closest("[data-copy]");
  if (copy) {
    const label = copy.querySelector(".copy-label");
    try {
      await navigator.clipboard.writeText(copy.closest("article").querySelector(".message-text").dataset.raw);
      label.textContent = "Copied";
    } catch {
      label.textContent = "Copy failed";
    }
    setTimeout(() => { label.textContent = ""; }, 2000);
    return;
  }
  const button = event.target.closest(".feedback button");
  if (!button) return;
  const group = button.parentElement;
  const response = await fetch("/feedback", {
    method: "POST", headers: jsonHeaders,
    body: JSON.stringify({ request_id: group.dataset.requestId, rating: button.dataset.rating }),
  });
  if (!response.ok) return;
  for (const other of group.children) other.setAttribute("aria-pressed", String(other === button));
});

function rememberChat(form, chatId, title) {
  if (form.dataset.chatId) return;
  form.dataset.chatId = chatId;
  const href = "/chat?chat_id=" + encodeURIComponent(chatId);
  history.replaceState(null, "", href);
  const item = document.createElement("li");
  const link = document.createElement("a");
  link.href = href;
  link.textContent = title.slice(0, 100);
  link.setAttribute("aria-current", "page");
  item.append(link);
  document.querySelector("#chat-list").prepend(item);
  document.querySelector("#no-chats")?.remove();
}

async function readEvents(stream, consume) {
  const reader = stream.getReader();
  const decode = new TextDecoder();
  let buffer = "";
  try {
    while (true) {
      const { value, done } = await reader.read();
      buffer += decode.decode(value, { stream: !done });
      const events = buffer.split(/\r?\n\r?\n/);
      buffer = events.pop();
      for (const event of events) {
        const lines = event.split(/\r?\n/);
        const type = lines.find((line) => line.startsWith("event:"))?.slice(6).trim();
        const data = lines.filter((line) => line.startsWith("data:")).map((line) => line.slice(5)).join("\n");
        if (type && data) consume(type, JSON.parse(data));
      }
      if (done) return;
    }
  } finally {
    reader.releaseLock();
  }
}

const question = document.querySelector("#question-form");
const conflictMessages = {
  prefer_newer: "Sources disagree. The answer uses the newer version.",
  refused: "Sources disagree. Their dates do not establish which version is newer.",
};
const field = question?.elements.question;
const sendButton = document.querySelector("#send");
let waiting = false;

function updateSend() {
  sendButton.disabled = waiting || !field.value.trim();
}

function autoGrow() {
  field.style.height = "auto";
  field.style.height = field.scrollHeight + "px";
}

function setWaiting(value) {
  waiting = value;
  updateSend();
}

question?.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (waiting) return;
  const error = question.querySelector("[data-error]");
  const formData = new FormData(question);
  const text = formData.get("question").trim();
  const versions = formData.getAll("version_ids");
  showError(error);
  if (!text || versions.length < 1 || versions.length > 20) {
    showError(error, "Enter a question and select between one and twenty source versions.");
    return;
  }
  setWaiting(true);
  let pending, userMessage, answered = false, scrollPending = false;
  try {
    const result = await fetch("/ask", {
      method: "POST", headers: jsonHeaders,
      body: JSON.stringify({ question: text, version_ids: versions, chat_id: question.dataset.chatId || null }),
    });
    if (result.status === 401) {
      location.assign("/login");
      return;
    }
    if (!result.ok) throw new Error(await responseError(result, "Could not send the question."));
    const empty = document.querySelector("#empty-chat");
    if (empty) empty.hidden = true;
    userMessage = addMessage(messages, "user", text);
    pending = addMessage(messages, "assistant", "");
    pending.content.append(typingIndicator());
    field.value = "";
    autoGrow();
    messages.scrollTop = messages.scrollHeight;
    let streamed;
    await readEvents(result.body, (type, data) => {
      if (type === "error") throw new Error(data.error.message);
      if (type === "token") {
        if (!streamed) {
          streamed = document.createTextNode("");
          pending.content.replaceChildren(streamed);
        }
        streamed.appendData(data.text);
        if (!scrollPending) {
          scrollPending = true;
          requestAnimationFrame(() => {
            messages.scrollTop = messages.scrollHeight;
            scrollPending = false;
          });
        }
        return;
      }
      if (type !== "answer") return;
      if (Object.hasOwn(conflictMessages, data.conflict_policy)) {
        const note = document.createElement("p");
        note.className = "conflict";
        note.setAttribute("role", "status");
        note.textContent = conflictMessages[data.conflict_policy];
        pending.content.before(note);
      }
      if (data.citations.length) pending.article.append(citationLinks(data.citations));
      renderAnswer(pending.content, data.answer, markerLinks(pending.article));
      pending.article.append(answerActions(result.headers.get("X-Request-ID")));
      rememberChat(question, data.chat_id, text);
      messages.scrollTop = messages.scrollHeight;
      answered = true;
    });
    if (!answered) throw new Error("The answer stream ended early. Send the question again.");
  } catch (failure) {
    pending?.article.remove();
    userMessage?.article.remove();
    if (userMessage) {
      field.value = text;
      autoGrow();
    }
    if (!messages.querySelector(".message")) {
      const empty = document.querySelector("#empty-chat");
      if (empty) empty.hidden = false;
    }
    showError(error, failure.message);
  } finally {
    setWaiting(false);
  }
});

const isMac = /Mac|iPhone|iPad/.test(navigator.platform);
const sendHint = document.querySelector("#send-hint");
if (sendHint && isMac) sendHint.textContent = "⌘ + Enter to send";
field?.addEventListener("input", () => {
  autoGrow();
  updateSend();
});
field?.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && (event.ctrlKey || event.metaKey) && !event.isComposing) {
    event.preventDefault();
    question.requestSubmit();
  }
});
if (field) updateSend();

for (const starter of document.querySelectorAll("[data-starter]")) {
  starter.addEventListener("click", () => {
    field.value = starter.dataset.starter;
    autoGrow();
    updateSend();
    question.requestSubmit();
  });
}

// Sources: chips row and popover
const sourceBoxes = () => [...document.querySelectorAll('input[name="version_ids"]')];
const chipList = document.querySelector("#source-chips");
const popover = document.querySelector("#sources-popover");
const popoverToggle = document.querySelector("#sources-toggle");

function syncChips() {
  if (!chipList) return;
  chipList.replaceChildren();
  for (const box of sourceBoxes().filter((item) => item.checked)) {
    const item = document.createElement("li");
    const name = document.createElement("span");
    name.textContent = box.dataset.name + " · " + box.dataset.detail;
    const remove = document.createElement("button");
    remove.type = "button";
    remove.dataset.uncheck = box.value;
    remove.textContent = "×";
    remove.setAttribute("aria-label", "Remove source " + box.dataset.name + " " + box.dataset.detail);
    item.append(name, remove);
    chipList.append(item);
  }
}

function setPopover(open) {
  popover.hidden = !open;
  popoverToggle.setAttribute("aria-expanded", String(open));
}

popoverToggle?.addEventListener("click", () => setPopover(popover.hidden));
document.addEventListener("click", (event) => {
  if (popover && !popover.hidden && !event.target.closest(".popover-wrap")) setPopover(false);
  const remove = event.target.closest("[data-uncheck]");
  if (remove) {
    sourceBoxes().find((box) => box.value === remove.dataset.uncheck).checked = false;
    syncChips();
  }
});
document.querySelector("#sources-list")?.addEventListener("change", syncChips);
syncChips();

async function refreshSources(versionId) {
  const checked = new Set(sourceBoxes().filter((box) => box.checked).map((box) => box.value));
  await window.htmx.ajax("GET", "/fragments/sources?selected=" + encodeURIComponent(versionId), {
    target: "#sources-list", swap: "innerHTML",
  });
  for (const box of sourceBoxes()) box.checked = checked.has(box.value) || box.value === versionId;
  syncChips();
}

// Upload from the chat page
const jobErrors = {
  invalid_pdf: "The PDF could not be accepted.",
  scanned_pdf: "This PDF is a scan. Upload a PDF with selectable text.",
  not_english: "This PDF is not in English. Only English PDFs are supported.",
  encrypted_pdf: "This PDF is encrypted or has security restrictions. Upload a copy without protection.",
  no_text_pdf: "This PDF has no text to read. It may be blank or only drawings. Upload a PDF with selectable text.",
  job_timeout: "Indexing took too long.",
  worker_failed: "Indexing stopped unexpectedly.",
  job_memory_limit: "Indexing exceeded its memory limit.",
  document_missing: "This document no longer exists.",
};
const uploadCards = document.querySelector("#upload-cards");

function uploadCard(name) {
  const card = document.createElement("div");
  card.className = "upload-card";
  const row = document.createElement("div");
  row.className = "row";
  const title = document.createElement("strong");
  title.textContent = name;
  const state = document.createElement("span");
  const dismiss = document.createElement("button");
  dismiss.type = "button";
  dismiss.className = "icon-button small";
  dismiss.setAttribute("aria-label", "Dismiss upload message");
  dismiss.append(icon("close"));
  dismiss.addEventListener("click", () => card.remove());
  const bar = document.createElement("progress");
  bar.max = 100;
  bar.value = 0;
  bar.setAttribute("aria-label", "Upload progress");
  const note = document.createElement("p");
  note.className = "help";
  note.hidden = true;
  row.append(title, state, dismiss);
  card.append(row, bar, note);
  uploadCards.append(card);
  const show = (status, text, spinner = false) => {
    state.className = "pill status-" + status;
    state.replaceChildren(...(spinner ? [Object.assign(document.createElement("span"), { className: "spinner" })] : []), text);
  };
  const fail = (message) => {
    card.classList.add("failed");
    bar.hidden = true;
    show("failed", "Failed");
    note.textContent = message;
    note.hidden = false;
  };
  show("queued", "Uploading…");
  return { card, bar, show, fail, note };
}

async function followJob(jobId, view) {
  view.bar.hidden = true;
  for (let attempt = 0; attempt < 300; attempt++) {
    const response = await fetch("/jobs/" + encodeURIComponent(jobId));
    if (response.status === 401) {
      location.assign("/login");
      return;
    }
    if (!response.ok) return view.fail(await responseError(response, "Could not check the upload."));
    const job = await response.json();
    if (job.status === "succeeded") {
      view.show("succeeded", "Ready");
      await refreshSources(job.result_version_id);
      view.note.textContent = "Added and selected as a source.";
      view.note.hidden = false;
      setTimeout(() => view.card.remove(), 5000);
      return;
    }
    if (job.status === "failed") {
      return view.fail(jobErrors[job.error_code] || "Indexing failed. Try uploading again.");
    }
    if (job.status === "running") view.show("running", "Indexing", true);
    else view.show("queued", "Queued");
    await sleep(2000);
  }
  view.fail("Indexing is taking long. Check the library for its status.");
}

function startChatUpload(file) {
  const view = uploadCard(file.name);
  if (!/\.pdf$/i.test(file.name)) return view.fail("Choose a PDF file.");
  if (file.size > Number(uploadCards.dataset.limit) * 1024 ** 2) {
    return view.fail("This PDF exceeds the upload size limit.");
  }
  uploadPdf(file, new URLSearchParams({ filename: file.name }), (percent) => { view.bar.value = percent; }, (request) => {
    if (request.status === 202) followJob(request.response.job_id, view);
    else if (request.status === 401) location.assign("/login");
    else view.fail(request.response?.error?.message || "Could not upload the PDF.");
  });
}

const chatFile = document.querySelector("#chat-pdf");
document.querySelector("#attach")?.addEventListener("click", () => chatFile.click());
chatFile?.addEventListener("change", () => {
  if (chatFile.files[0]) startChatUpload(chatFile.files[0]);
  chatFile.value = "";
});

const conversation = document.querySelector("#conversation");
const dropOverlay = document.querySelector("#drop-overlay");
let dragDepth = 0;
const hasFiles = (event) => event.dataTransfer?.types.includes("Files");
conversation?.addEventListener("dragenter", (event) => {
  if (!hasFiles(event)) return;
  dragDepth++;
  dropOverlay.hidden = false;
});
conversation?.addEventListener("dragover", (event) => {
  if (hasFiles(event)) event.preventDefault();
});
conversation?.addEventListener("dragleave", (event) => {
  if (!hasFiles(event)) return;
  dragDepth = Math.max(0, dragDepth - 1);
  if (!dragDepth) dropOverlay.hidden = true;
});
conversation?.addEventListener("drop", (event) => {
  if (!hasFiles(event)) return;
  event.preventDefault();
  dragDepth = 0;
  dropOverlay.hidden = true;
  for (const file of event.dataTransfer.files) startChatUpload(file);
});

// Citation side panel
const panel = document.querySelector("#panel");
const panelBody = document.querySelector("#panel-body");
const panelClose = document.querySelector("#panel-close");
const scrim = document.querySelector("#scrim");
const sidebar = document.querySelector("#sidebar");
const menuToggle = document.querySelector("#menu-toggle");
let panelOpener = null;

function syncScrim() {
  scrim.hidden = panel.hidden && !sidebar.classList.contains("open");
}

async function openPanel(href, opener) {
  if (opener) panelOpener = opener;
  panel.hidden = false;
  syncScrim();
  panelBody.setAttribute("aria-busy", "true");
  panelBody.textContent = "Loading…";
  panelClose.focus();
  try {
    const response = await fetch(href.replace("/citations/", "/fragments/citations/"));
    if (response.redirected) {
      location.assign("/login");
      return;
    }
    if (!response.ok) throw new Error(await responseError(response, "Could not load this source."));
    const fragment = new DOMParser().parseFromString(await response.text(), "text/html");
    panelBody.replaceChildren(...fragment.body.childNodes);
  } catch (failure) {
    const note = document.createElement("p");
    note.className = "error";
    note.textContent = failure.message;
    panelBody.replaceChildren(note);
  } finally {
    panelBody.removeAttribute("aria-busy");
  }
}

function closePanel() {
  panel.hidden = true;
  syncScrim();
  panelOpener?.focus();
  panelOpener = null;
}

function setDrawer(open) {
  sidebar.classList.toggle("open", open);
  menuToggle.setAttribute("aria-expanded", String(open));
  syncScrim();
}

panelClose?.addEventListener("click", closePanel);
menuToggle?.addEventListener("click", () => setDrawer(!sidebar.classList.contains("open")));
scrim?.addEventListener("click", () => {
  if (!panel.hidden) closePanel();
  setDrawer(false);
});
panelBody?.addEventListener("click", (event) => {
  const tab = event.target.closest(".page-tabs a");
  if (!tab) return;
  event.preventDefault();
  openPanel(tab.getAttribute("href"));
});
messages?.addEventListener("click", (event) => {
  const chip = event.target.closest("a.chip");
  if (!chip || event.ctrlKey || event.metaKey || event.shiftKey || event.button !== 0) return;
  event.preventDefault();
  openPanel(chip.getAttribute("href"), chip);
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    if (popover && !popover.hidden) {
      setPopover(false);
      popoverToggle.focus();
    } else if (panel && !panel.hidden) closePanel();
    else if (sidebar?.classList.contains("open")) {
      setDrawer(false);
      menuToggle.focus();
    }
    return;
  }
  if (event.key === "Tab" && panel && !panel.hidden) {
    const items = [...panel.querySelectorAll('a[href], button:not([disabled]), [tabindex="0"]')];
    const first = items[0], last = items.at(-1);
    if (!items.length) return;
    if (!panel.contains(document.activeElement)) {
      event.preventDefault();
      first.focus();
    } else if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
    return;
  }
  const newChat = (event.altKey && event.code === "KeyN") || (event.ctrlKey && event.shiftKey && event.code === "KeyO");
  if (newChat && document.querySelector("#new-chat")) {
    event.preventDefault();
    location.assign("/chat");
  }
});
