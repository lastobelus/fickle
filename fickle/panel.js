"use strict";

const get = id => document.getElementById(id);
const editor = get("editor");
const questions = get("questions");
const addForm = get("add-form");
const notes = get("notes");
const reviewSelect = get("reviews");
const drafts = new Map();
const imageUrls = new Map();
const tokenKey = "fickle.panel.token";
const outboxKey = "fickle.panel.pending";
const signalMeaning = [
  "Hard to tell apart. Keep refining.", "Leaning toward more refinement.",
  "Center. No guidance on further work.", "Leaning toward settled.", "Settled. This quality is done."
];
const sides = ["A", "B"];
const ticket = new URLSearchParams(location.hash.slice(1)).get("ticket");

let token;
let state;
let connected = false;
let selected = new URLSearchParams(location.search).get("reviewId");
let rendered = null;
let renderNavKey = "";
let drag = null;
let focusPending = null;
let stateRequest = 0;
let appliedState = 0;

function safe(value) {
  return String(value).replace(/[&<>"']/g, character => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  })[character]);
}

function review(id = selected) {
  return state?.reviews.find(item => item.reviewId === id);
}

function answer(id = selected) {
  return drafts.get(id)?.answer ?? review(id)?.answer;
}

function isBound(id = selected) {
  return connected && state?.foreground?.reviewId === id && state.foreground.visible.length > 0;
}

async function request(path, options = {}) {
  const headers = { ...options.headers };
  if (options.body) headers["Content-Type"] = "application/json";
  if (token) headers.Authorization = "Bearer " + token;
  const response = await fetch(path, { cache: "no-store", ...options, headers });
  if (!response.ok) {
    const result = await response.json().catch(() => ({}));
    const error = new Error(result.error || "Fickle could not complete the request.");
    error.status = response.status;
    throw error;
  }
  return response.status === 204 ? null : response.json();
}

function renderStatus() {
  const draft = drafts.get(selected);
  const output = get("save-status");
  output.dataset.error = Boolean(draft?.error || draft?.conflict);
  output.textContent = draft?.conflict
    ? "This review changed in another tab. Your unsaved input is still here. Copy anything you need, then reload."
    : draft?.error ?? (draft ? "Saving…" : answer()?.revision > 0 ? "Saved to Fickle" : "Edits save to Fickle as you go.");
  get("retry").hidden = !draft?.error || draft.conflict || !isBound();
}

function retainPending() {
  const records = Array.from(drafts, ([id, draft]) => [id, { ...draft, sent: false }]);
  try {
    if (records.length) sessionStorage.setItem(outboxKey, JSON.stringify(records));
    else sessionStorage.removeItem(outboxKey);
  } catch {
    // The active panel still holds the drafts until a save succeeds.
  }
}

function change(apply) {
  if (!isBound() || editor.disabled) return;
  const draft = drafts.get(selected) ?? {
    answer: structuredClone(review().answer), pending: 0, sent: false, error: null
  };
  apply(draft.answer);
  draft.pending += 1;
  draft.binding = state.bindingRevision;
  drafts.set(selected, draft);
  retainPending();
  renderStatus();
  void save(selected);
}

async function save(id) {
  const draft = drafts.get(id);
  if (!draft || draft.sent || draft.conflict || draft.error) return;
  if (!isBound(id)) {
    draft.waiting = true;
    draft.error = "Bring this preview forward to save the pending edit.";
    renderStatus();
    return;
  }
  draft.sent = true;
  const pending = draft.pending;
  try {
    const result = await request("/v1/reviews/" + encodeURIComponent(id) + "/answer", {
      method: "PATCH",
      body: JSON.stringify({ ...draft.answer, bindingRevision: draft.binding, stateRevision: state.stateRevision })
    });
    if (review(id).answer.revision <= result.revision) review(id).answer = result;
    if (id === selected) rendered = { id, revision: result.revision };
    if (pending === draft.pending) drafts.delete(id);
    else draft.answer.revision = result.revision;
  } catch (error) {
    // A presentation mismatch can be retried after a new foreground confirmation.
    // An answer conflict keeps this draft visible until the owner can copy it.
    await refresh().catch(() => {});
    if (error.status === 409 && review(id)?.answer.revision !== draft.answer.revision) {
      draft.conflict = true;
    } else {
      draft.waiting = error.status === 409 || !error.status;
      draft.error = isBound(id) ? error.message : "Bring this preview forward to save the pending edit.";
    }
  } finally {
    draft.sent = false;
    retainPending();
    renderStatus();
  }
  if (drafts.get(id) === draft && !draft.error && !draft.conflict) void save(id);
}

function renderBinding() {
  const foreground = state?.foreground;
  const active = review();
  const bound = isBound();
  const binding = get("binding");
  const frontTitle = foreground ? review(foreground.reviewId)?.title : null;
  binding.dataset.locked = !bound;
  if (focusPending?.id === selected && (bound || focusPending.until < Date.now())) focusPending = null;
  binding.textContent = bound
    ? "Answering for " + active.title + " · " + foreground.visible.join(" + ") + " visible"
    : focusPending?.id === selected
      ? "Waiting for the preview to come forward…"
      : frontTitle
        ? frontTitle + " is in front. Editing paused for this review."
        : "Saved answers are readable here. Bring a preview forward to edit.";
  if (!bound) cancelDrag();
  editor.disabled = !bound;
  get("focus").disabled = !connected || bound || focusPending?.id === selected;
  get("title").textContent = active.title;
  get("prompt").textContent = active.prompt ?? "";
  get("choices").innerHTML = sides.map(side => {
    const shown = bound && foreground.visible.includes(side);
    const label = active.choices[side].label;
    const status = shown ? "Visible" : bound ? "Offscreen" : "In background";
    return `<figure class="choice tone-${side.toLowerCase()}" data-visible="${shown}">
      <figcaption><span class="letter">${side}</span><div class="choice-caption">${safe(label)}<span>${status}</span></div></figcaption>
    </figure>`;
  }).join("");
}

function selectionList() {
  const options = state.reviews.map(item => [item.reviewId, item.title]);
  const key = JSON.stringify(options);
  if (key === renderNavKey) return;
  reviewSelect.replaceChildren(...options.map(([id, title]) => new Option(title, id)));
  renderNavKey = key;
}

async function refresh() {
  const generation = ++stateRequest;
  const next = await request("/v1/state");
  if (generation < appliedState) return;
  appliedState = generation;
  for (const remote of next.reviews) {
    const recent = review(remote.reviewId);
    if (recent && recent.answer.revision > remote.answer.revision) remote.answer = recent.answer;
  }
  const previousId = selected;
  if (!next.reviews.some(item => item.reviewId === selected)) selected = next.reviews[0]?.reviewId;
  state = next;
  connected = true;
  selectionList();
  reviewSelect.hidden = !review();
  get("review").hidden = !review();
  get("import").hidden = false;
  get("connection").textContent = review() ? "" : "Waiting for a review request.";
  if (!review()) return;
  reviewSelect.value = selected;
  renderBinding();
  if (previousId !== selected || rendered?.id !== selected ||
      (!drafts.has(selected) && rendered?.revision !== answer().revision)) {
    renderQuestions();
    notes.value = answer().notes;
  }
  renderStatus();
  for (const [id, draft] of drafts) {
    if (!draft.waiting || draft.sent || draft.conflict || !isBound(id)) continue;
    draft.waiting = false;
    if (review(id).answer.revision !== draft.answer.revision) {
      draft.conflict = true;
      retainPending();
      renderStatus();
      continue;
    }
    draft.binding = state.bindingRevision;
    draft.error = null;
    void save(id);
  }
}

function preferenceText(choice, value) {
  if (value === null) return "Unrated";
  if (value === 4) return "4 · Even";
  return value + ", favors " + choice[value < 4 ? "A" : "B"].label;
}

function stillsMarkup(stills) {
  if (!stills || !Object.keys(stills).length) return "";
  return `<details class="references"><summary>Compare reference stills</summary><div class="reference-pair">
    ${sides.filter(side => stills[side]).map(side => `<figure class="tone-${side.toLowerCase()}">
      <div class="reference-image"><img alt="${safe("Choice " + side + " · " + review().choices[side].label)}" data-media="${safe(stills[side])}" hidden></div>
      <figcaption><span class="letter">${side}</span> ${safe(review().choices[side].label)}</figcaption></figure>`).join("")}
    </div></details>`;
}

function displayDimensions() {
  const definitions = new Map(review().dimensions.map(dimension => [dimension.id, dimension]));
  return answer().dimensions.map(dimension => ({ ...dimension, ...definitions.get(dimension.id) }));
}

function renderQuestions() {
  cancelDrag();
  const openStills = new Set(Array.from(questions.querySelectorAll(".references[open]"), details => details.closest("li").dataset.id));
  const active = review();
  const pair = active.choices;
  const dimensions = displayDimensions();
  questions.innerHTML = dimensions.map(dimension => {
    const { label, preference, signal = 0, description, stills } = dimension;
    const id = safe(dimension.id);
    const labelText = safe(label);
    const unrated = preference === null;
    return `<li class="question" data-id="${id}">
      <div class="question-heading">
        <div class="question-title">
          <button class="grip" type="button" aria-label="Reorder ${labelText}" aria-keyshortcuts="ArrowUp ArrowDown" aria-describedby="reorder-help" title="Drag the grip to reorder, or focus it and press Up or Down."></button>
          <h3><label for="rating-${id}">${labelText}</label></h3>
        </div>
        <div class="signal-control">
          <span class="signal-end" aria-hidden="true">?</span>
          <div class="signal-track"><input class="signal-input" type="range" min="-2" max="2" step="1" value="${signal}" aria-label="Noise to signal for ${labelText}" aria-describedby="signal-help" aria-valuetext="${signalMeaning[signal + 2]}"></div>
          <span class="signal-end" aria-hidden="true">👍</span>
        </div>
      </div>
      ${description ? `<p class="question-desc" id="desc-${id}">${safe(description)}</p>` : ""}
      <div class="rating">
        <div class="rating-ends">
          <span class="tone-a">A · ${safe(pair.A.label)}</span>
          <output class="rating-value" for="rating-${id}" data-unrated="${unrated}">${unrated || preference === 4 ? preferenceText(pair, preference) : preference + " / 7"}</output>
          <span class="tone-b">B · ${safe(pair.B.label)}</span>
        </div>
        <input id="rating-${id}" type="range" min="1" max="7" step="1" value="${preference ?? 4}"
          data-unrated="${unrated}" aria-valuetext="${safe(preferenceText(pair, preference))}" ${description ? `aria-describedby="desc-${id}"` : ""}>
        <div class="ticks" aria-hidden="true">${Array.from({length: 7}, (_, index) => `<span data-picked="${preference === index + 1}">${index + 1}</span>`).join("")}</div>
      </div>
      ${stillsMarkup(stills)}
    </li>`;
  }).join("");
  const position = addForm.elements.position;
  const before = position.value;
  position.replaceChildren(...dimensions.map(item => new Option("Before " + item.label, item.id)), new Option("At the end", ""));
  if (dimensions.some(item => item.id === before)) position.value = before;
  rendered = { id: selected, revision: answer().revision };

  for (const details of questions.querySelectorAll(".references")) {
    details.addEventListener("toggle", () => {
      if (details.open) void loadStills(details);
    });
    if (openStills.has(details.closest("li").dataset.id)) details.open = true;
  }
}

async function loadStills(details) {
  for (const image of details.querySelectorAll("img[data-media]")) {
    const path = image.dataset.media;
    if (!path.startsWith("/v1/")) continue;
    try {
      if (!imageUrls.has(path)) {
        imageUrls.set(path, (async () => {
          const response = await fetch(path, { headers: { Authorization: "Bearer " + token }, cache: "no-store" });
          if (!response.ok) throw new Error("Could not load reference still.");
          return URL.createObjectURL(await response.blob());
        })());
      }
      image.src = await imageUrls.get(path);
      image.hidden = false;
    } catch {
      imageUrls.delete(path);
      image.parentElement.textContent = "Reference still unavailable";
    }
  }
}

function rate(input) {
  if (!input.matches('input[type="range"]') || !isBound() || editor.disabled) return;
  const card = input.closest(".question");
  const signal = input.classList.contains("signal-input");
  const field = signal ? "signal" : "preference";
  const dimension = answer().dimensions.find(item => item.id === card.dataset.id);
  const value = Number(input.value);
  if (dimension[field] === value) return;
  change(draft => { draft.dimensions.find(item => item.id === dimension.id)[field] = value; });
  input.setAttribute("aria-valuetext", signal ? signalMeaning[value + 2] : preferenceText(review().choices, value));
  if (signal) return;
  input.dataset.unrated = "false";
  const output = card.querySelector("output");
  output.dataset.unrated = "false";
  output.value = value === 4 ? "4 · Even" : value + " / 7";
  for (const [index, tick] of Array.from(card.querySelectorAll(".ticks span")).entries()) {
    tick.dataset.picked = index + 1 === value;
  }
}

function reorder(from, to, keyboard = false) {
  if (!isBound() || from === to || to < 0 || to >= answer().dimensions.length) return;
  const label = displayDimensions()[from].label;
  change(draft => {
    const [dimension] = draft.dimensions.splice(from, 1);
    draft.dimensions.splice(to, 0, dimension);
  });
  renderQuestions();
  get("announcement").textContent = label + " moved to position " + (to + 1) + ".";
  const grip = questions.children[to].querySelector(".grip");
  grip.focus({ preventScroll: true });
  if (keyboard) grip.scrollIntoView({ block: "nearest" });
}

questions.addEventListener("input", event => rate(event.target));
questions.addEventListener("pointerup", event => rate(event.target));
questions.addEventListener("keydown", event => {
  if (event.key === "Enter" && event.target.matches('input[type="range"]')) rate(event.target);
  const step = event.key === "ArrowUp" ? -1 : event.key === "ArrowDown" ? 1 : 0;
  if (!step || !event.target.matches(".grip") || !isBound() || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey) return;
  event.preventDefault();
  if (!drag) {
    const index = Array.from(questions.children).indexOf(event.target.closest(".question"));
    reorder(index, index + step, true);
  }
});

function paintDrag() {
  const { card, others, y, startY, startScroll } = drag;
  const next = others.findIndex(other => {
    const bounds = other.getBoundingClientRect();
    return y < bounds.top + bounds.height / 2;
  });
  drag.to = next === -1 ? others.length : next;
  const marker = next === -1 ? others.at(-1) : others[next];
  if (drag.marker && drag.marker !== marker) delete drag.marker.dataset.drop;
  drag.marker = marker;
  if (marker) {
    if (drag.to === drag.from) delete marker.dataset.drop;
    else marker.dataset.drop = next === -1 ? "after" : "before";
  }
  // Compensate for panel scrolling so the whole card stays under the captured pointer.
  card.style.setProperty("--drag-y", `${y - startY + window.scrollY - startScroll}px`);
}

function animateDrag() {
  if (!drag) return;
  const edge = 50;
  const top = get("review-header").getBoundingClientRect().bottom + edge;
  const bottom = window.innerHeight - edge;
  const distance = drag.y < top ? drag.y - top : Math.max(0, drag.y - bottom);
  if (distance !== 0) window.scrollBy(0, Math.sign(distance) * Math.min(18, Math.ceil(Math.abs(distance) * .34)));
  paintDrag();
  drag.frame = requestAnimationFrame(animateDrag);
}

function cancelDrag() {
  if (!drag) return;
  const { card, grip, marker, pointerId, frame } = drag;
  drag = null;
  cancelAnimationFrame(frame);
  delete card.dataset.dragging;
  card.style.removeProperty("--drag-y");
  if (marker) delete marker.dataset.drop;
  if (grip.hasPointerCapture(pointerId)) grip.releasePointerCapture(pointerId);
}

questions.addEventListener("pointerdown", event => {
  const grip = event.target.closest(".grip");
  if (!grip || editor.disabled || drag || !event.isPrimary || event.button !== 0) return;
  event.preventDefault();
  grip.focus({ preventScroll: true });
  grip.setPointerCapture(event.pointerId);
  const card = grip.closest(".question");
  const cards = [...questions.children];
  const from = cards.indexOf(card);
  drag = {
    card, grip, from, to: from, others: cards.filter(candidate => candidate !== card),
    pointerId: event.pointerId, startX: event.clientX, startY: event.clientY, y: event.clientY,
    startScroll: window.scrollY, marker: null, frame: 0
  };
});

questions.addEventListener("pointermove", event => {
  if (drag?.pointerId !== event.pointerId) return;
  drag.y = event.clientY;
  if (!drag.frame && Math.hypot(event.clientX - drag.startX, drag.y - drag.startY) < 4) return;
  if (!drag.frame) {
    drag.card.dataset.dragging = "";
    drag.frame = requestAnimationFrame(animateDrag);
  }
  paintDrag();
});

questions.addEventListener("pointerup", event => {
  if (drag?.pointerId !== event.pointerId) return;
  if (drag.frame) {
    drag.y = event.clientY;
    paintDrag();
  }
  const { from, to } = drag;
  cancelDrag();
  if (!editor.disabled) reorder(from, to);
});

for (const eventName of ["pointercancel", "lostpointercapture"]) {
  questions.addEventListener(eventName, event => {
    if (drag?.pointerId === event.pointerId) cancelDrag();
  });
}
window.addEventListener("blur", cancelDrag);
window.addEventListener("keydown", event => {
  if (event.key === "Escape" && drag) {
    event.preventDefault();
    cancelDrag();
  }
});

function closeAdd() {
  addForm.reset();
  addForm.hidden = true;
  get("add").ariaExpanded = "false";
}

get("add").addEventListener("click", () => {
  if (!isBound()) return;
  if (!addForm.hidden) {
    closeAdd();
    return;
  }
  addForm.hidden = false;
  addForm.elements.position.value = "";
  get("add").ariaExpanded = "true";
  addForm.elements.label.focus();
});
get("cancel-add").addEventListener("click", () => {
  closeAdd();
  get("add").focus();
});
addForm.elements.label.addEventListener("input", () => addForm.elements.label.setCustomValidity(""));
addForm.addEventListener("submit", event => {
  event.preventDefault();
  if (!isBound()) return;
  const label = addForm.elements.label.value.trim();
  if (!label) {
    addForm.elements.label.setCustomValidity("Enter a slider label.");
    addForm.elements.label.reportValidity();
    return;
  }
  const position = addForm.elements.position.value;
  const id = "custom-" + crypto.randomUUID();
  const dimension = { id, label, description: addForm.elements.description.value.trim(), preference: null, signal: 0 };
  change(draft => {
    const index = position ? draft.dimensions.findIndex(item => item.id === position) : draft.dimensions.length;
    draft.dimensions.splice(index, 0, dimension);
  });
  closeAdd();
  renderQuestions();
  get("rating-" + id).focus();
});
notes.addEventListener("input", () => change(draft => { draft.notes = notes.value; }));

async function sendFocus(raise) {
  const id = selected;
  if (!id) return;
  try {
    if (raise) {
      focusPending = { id, until: Date.now() + 4000 };
      renderBinding();
    }
    await request("/v1/reviews/" + encodeURIComponent(id) + "/focus", {
      method: "POST", body: JSON.stringify({ raise })
    });
    await refresh();
  } catch (error) {
    focusPending = null;
    get("binding").textContent = error.message;
  }
}
function emphasizeWhenFocused() {
  if (!connected || !selected || focusPending?.id === selected) return;
  void sendFocus(false);
}
window.addEventListener("focus", emphasizeWhenFocused);
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible") emphasizeWhenFocused();
});
// LastCode's environment Browser resumes the streamed document when reselected.
document.addEventListener("resume", emphasizeWhenFocused);
document.addEventListener("pointerdown", event => {
  if (!event.target.closest("#focus, #reviews")) emphasizeWhenFocused();
});

reviewSelect.addEventListener("change", () => {
  closeAdd();
  selected = reviewSelect.value;
  const url = new URL(location.href);
  url.searchParams.set("reviewId", selected);
  history.replaceState(null, "", url);
  renderBinding();
  renderQuestions();
  notes.value = answer().notes;
  renderStatus();
  void sendFocus(false);
});
get("focus").addEventListener("click", () => void sendFocus(true));

get("retry").addEventListener("click", () => {
  const draft = drafts.get(selected);
  if (!draft || !isBound()) return;
  draft.error = null;
  draft.binding = state.bindingRevision;
  renderStatus();
  void save(selected);
});

get("import-form").addEventListener("submit", async event => {
  event.preventDefault();
  const status = get("import-status");
  try {
    const file = get("draft-file").files[0];
    const bundle = JSON.parse(await file.text());
    const result = await request("/v1/import/legacy", { method: "POST", body: JSON.stringify(bundle) });
    status.textContent = result.imported + " imported · " + result.skipped + " already present";
    await refresh();
  } catch (error) {
    status.textContent = error.message;
  }
});

async function poll() {
  try {
    await refresh();
  } catch (error) {
    connected = false;
    cancelDrag();
    editor.disabled = true;
    get("focus").disabled = true;
    if (error.status === 401) {
      get("connection").textContent = "This panel link has expired. Get a new one with fickle panel link.";
      return;
    }
    get("connection").textContent = "Fickle is disconnected. Reconnecting…";
  }
  setTimeout(poll, 450);
}

async function start() {
  try {
    token = sessionStorage.getItem(tokenKey);
    try {
      for (const [id, draft] of JSON.parse(sessionStorage.getItem(outboxKey) ?? "[]")) {
        drafts.set(id, { ...draft, sent: false, waiting: true });
      }
    } catch {
      sessionStorage.removeItem(outboxKey);
    }
    if (ticket) {
      try {
        const session = await request("/v1/panel/session", {
          method: "POST", body: JSON.stringify({ ticket })
        });
        token = session.token;
        sessionStorage.setItem(tokenKey, token);
      } catch (error) {
        if (!token) throw error;
      } finally {
        history.replaceState(null, "", location.pathname + location.search);
      }
    }
    if (!token) throw new Error("No panel ticket.");
    await poll();
    if (document.hasFocus()) emphasizeWhenFocused();
  } catch {
    get("connection").textContent = "This panel link has expired or is incomplete. Get a new one with fickle panel link.";
  }
}
void start();
