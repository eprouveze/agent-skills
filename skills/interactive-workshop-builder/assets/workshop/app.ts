type Joint = { status?: string; decision?: string; nextAction?: string; owner?: string; due?: string };
type Feedback = { position?: string; note?: string };
type Change = { feedback?: Record<string, Feedback>; joint?: Joint };
type Topic = { id: string; title: string; question: string; evidence: string; source: string };
type Session = { id: string; title: string; objective: string; topics: Topic[] };
type Workshop = { id: string; title: string; documentTitle: string; perspectives: { id: string; label: string }[]; sessions: Session[] };
type ParticipantSubmission = Feedback & { revision: number };
type State = { revision: number; savedAt: string | null; edits: Record<string, Change> };
type SpeechEvent = { results: ArrayLike<ArrayLike<{ transcript: string }>> };
type Recognizer = {
  processLocally?: boolean;
  lang: string;
  start(): void;
  stop(): void;
  onresult: ((event: SpeechEvent) => void) | null;
  onerror: ((error: { error: string }) => void) | null;
  onend: (() => void) | null;
};

const byId = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;
const node = <K extends keyof HTMLElementTagNameMap>(tag: K, text?: string, className?: string) => {
  const element = document.createElement(tag);
  if (text) element.textContent = text;
  if (className) element.className = className;
  return element;
};

let workshop: Workshop;
let state: State;
let active = "";
let pending = new Map<string, Change>();
let saving: Promise<boolean> | undefined;
let timer = 0;
let recognizer: Recognizer | undefined;
let navigating = false;
let participantMode = false;
let participantRefreshing = false;
const saveStatus = byId("save-status");
const panel = byId("panel");

async function request<T>(path: string, payload?: object): Promise<T> {
  const response = await fetch(path, payload
    ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }
    : undefined);
  if (!response.ok) {
    const problem = await response.json().catch(() => ({}));
    throw new Error(problem.error || "The local server could not complete the request.");
  }
  return response.json();
}

function say(text: string, error = false) {
  saveStatus.textContent = text;
  saveStatus.classList.toggle("error", error);
}

function saved() {
  say(state.savedAt ? "Saved at " + new Date(state.savedAt).toLocaleTimeString() : "Ready to record decisions");
}

function edit(id: string, change: Change) {
  state.edits[id] = change;
  pending.set(id, structuredClone(change));
  say("Saving…");
  clearTimeout(timer);
  timer = window.setTimeout(() => void flush(), 350);
}

async function flush(): Promise<boolean> {
  clearTimeout(timer);
  if (saving) return (await saving) && flush();
  if (!pending.size) return true;
  saving = (async () => {
    while (pending.size) {
      const [id, change] = pending.entries().next().value!;
      try {
        const result = await request<State>("/api/save", { revision: state.revision, topicId: id, change });
        state.revision = result.revision;
        state.savedAt = result.savedAt;
        if (pending.get(id) === change) pending.delete(id);
      } catch (error) {
        say("Unsaved changes. " + (error as Error).message, true);
        return false;
      }
    }
    saved();
    return true;
  })();
  const result = await saving;
  saving = undefined;
  return result;
}

function stops() {
  return workshop.sessions.flatMap(day => ["recap-" + day.id, ...day.topics.map(topic => topic.id)]);
}

async function go(id: string) {
  if (navigating) return;
  navigating = true;
  panel.inert = true;
  byId("agenda").inert = true;
  try {
    if (!await flush()) return;
    recognizer?.stop();
    active = id;
    history.replaceState(null, "", "#" + encodeURIComponent(id));
    render();
    if (participantMode) await publishTopic();
  } finally {
    panel.inert = false;
    byId("agenda").inert = false;
    navigating = false;
  }
  panel.focus();
}

function button(text: string, action: () => unknown, style?: string) {
  const result = node("button", text, style);
  result.type = "button";
  result.addEventListener("click", action);
  return result;
}

function renderAgenda() {
  const agenda = byId("agenda");
  agenda.replaceChildren();
  const topics = workshop.sessions.flatMap(day => day.topics);
  const count = topics.filter(topic => ["agreed in principle", "approved"].includes(
    state.edits[topic.id]?.joint?.status ?? "")).length;
  byId("progress").textContent = `${count} of ${topics.length} topics agreed`;
  for (const day of workshop.sessions) {
    const section = node("section");
    section.append(node("h3", day.title));
    const route = (id: string, text: string) => {
      const item = button(text, () => go(id));
      if (id === active) item.setAttribute("aria-current", "step");
      section.append(item);
    };
    route("recap-" + day.id, "Overview and recap");
    day.topics.forEach(topic => route(topic.id, topic.title));
    agenda.append(section);
  }
}

function renderRecap(day: Session, index: number) {
  panel.append(node("h2", day.title), node("p", day.objective, "question"));
  if (!index) return;
  const recap = node("section", undefined, "recap");
  recap.append(node("h3", "Carry-forward from earlier sessions"));
  for (const earlier of workshop.sessions.slice(0, index)) {
    recap.append(node("h4", earlier.title));
    const list = node("ul");
    for (const topic of earlier.topics) {
      const joint = state.edits[topic.id]?.joint;
      const summary = [topic.title, joint?.status ?? "open", joint?.decision || "No joint wording recorded",
        joint?.nextAction && "Next: " + joint.nextAction, joint?.owner && "Owner: " + joint.owner, joint?.due].filter(Boolean);
      list.append(node("li", summary.join(" · ")));
    }
    recap.append(list);
  }
  panel.append(recap);
}

function dictation(field: HTMLTextAreaElement) {
  const controls = node("div", undefined, "dictation");
  const info = node("p", undefined, "source");
  info.setAttribute("role", "status");
  const host = window as unknown as { SpeechRecognition?: new () => Recognizer; webkitSpeechRecognition?: new () => Recognizer };
  const Speech = host.SpeechRecognition ?? host.webkitSpeechRecognition;
  const start = button("Dictate locally", () => {
    if (!Speech) return;
    if (recognizer) {
      recognizer.stop();
      return;
    }
    const session = new Speech();
    if (!("processLocally" in session)) {
      info.textContent = "This browser does not expose on-device dictation. You can type or paste notes.";
      return;
    }
    session.processLocally = true;
    session.lang = document.documentElement.lang || "en";
    session.onresult = event => {
      const text = Array.from(event.results, result => result[0]?.transcript ?? "").join(" ").trim();
      if (text) {
        field.value = [field.value.trimEnd(), text].filter(Boolean).join(" ");
        field.dispatchEvent(new Event("input"));
      }
    };
    session.onerror = ({ error }) => { info.textContent = "Dictation unavailable (" + error + "). You can type or paste notes."; };
    session.onend = () => {
      recognizer = undefined;
      start.textContent = "Dictate locally";
      if (info.textContent === "Listening…") info.textContent = "";
    };
    try {
      session.start();
      recognizer = session;
      start.textContent = "Stop dictation";
      info.textContent = "Listening…";
    } catch {
      info.textContent = "Could not start dictation. You can type or paste notes.";
    }
  });
  if (!Speech) {
    start.disabled = true;
    info.textContent = "Dictation is unavailable in this browser.";
  }
  controls.append(start, info);
  return controls;
}

function field<T extends HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>(
  wrapper: HTMLElement, control: T, id: string, label: string, value: string,
  change: (value: string) => boolean | void, event = "input"
) {
  const caption = node("label", label);
  caption.htmlFor = id;
  control.id = id;
  control.value = value;
  control.addEventListener(event, () => change(control.value));
  wrapper.append(caption, control);
  return control;
}

function renderTopic(topic: Topic) {
  const change = state.edits[topic.id] ?? {};
  const feedback = change.feedback ??= {};
  const joint = change.joint ??= {};
  const record = () => edit(topic.id, change);
  panel.append(node("h2", topic.title), node("p", topic.question, "question"));
  const evidence = node("section", undefined, "evidence");
  evidence.append(node("h3", "Current wording and evidence"), node("p", topic.evidence), node("p", topic.source, "source"));
  panel.append(evidence);
  const cards = node("div", undefined, "feedback");
  for (const perspective of workshop.perspectives) {
    const card = node("section", undefined, "card");
    card.append(node("h3", perspective.label));
    if (participantMode) {
      const received = node("div", undefined, "submitted-feedback");
      received.dataset.perspective = perspective.id;
      const position = node("span", "Awaiting submission", "submitted-position");
      position.setAttribute("role", "status");
      const note = node("p", undefined, "submitted-note");
      note.hidden = true;
      received.append(node("strong", "Participant position"), position, note);
      card.append(received, node("p", "Facilitator notes", "source"));
    }
    const response = feedback[perspective.id] ??= {};
    const choices = node("div", undefined, "choices");
    choices.setAttribute("role", "group");
    choices.setAttribute("aria-label", perspective.label + " position");
    for (const position of ["support", "concern", "needs evidence"]) {
      const choice = button(position[0].toUpperCase() + position.slice(1), () => {
        response.position = response.position === position ? "" : position;
        Array.from(choices.children).forEach(child => child.setAttribute("aria-pressed", String(child === choice && response.position !== "")));
        record();
      });
      choice.setAttribute("aria-pressed", String(response.position === position));
      choices.append(choice);
    }
    card.append(choices);
    const comment = field(card, node("textarea"), "comment-" + perspective.id, "Working comment", response.note ?? "",
      value => { response.note = value; record(); });
    card.append(dictation(comment));
    cards.append(card);
  }
  panel.append(cards);
  const outcome = node("section", undefined, "joint");
  outcome.append(node("h3", "Joint outcome"));
  const decision = field(outcome, node("textarea"), "joint-decision", "Joint wording", joint.decision ?? "", value => {
    joint.decision = value;
    if (!value.trim() && ["agreed in principle", "approved"].includes(joint.status ?? "")) {
      joint.status = "open";
      select.value = "open";
      renderAgenda();
    }
    record();
  });
  outcome.append(dictation(decision));
  const fields = node("div", undefined, "fields");
  const select = node("select");
  for (const status of ["open", "proposed", "agreed in principle", "approved", "deferred"]) {
    const option = node("option", status[0].toUpperCase() + status.slice(1));
    option.value = status;
    select.append(option);
  }
  field(fields, select, "joint-status", "Status", joint.status ?? "open", value => {
    if (["agreed in principle", "approved"].includes(value) && !joint.decision?.trim()) {
      select.value = joint.status ?? "open";
      say("Enter the joint wording before choosing this status.", true);
      decision.focus();
      return;
    }
    joint.status = value;
    record();
    renderAgenda();
  }, "change");
  for (const [key, label, type] of [["nextAction", "Next action", "text"], ["owner", "Owner", "text"], ["due", "Due date", "date"]] as const) {
    const input = node("input");
    input.type = type;
    field(fields, input, key, label, joint[key] ?? "", value => { joint[key] = value; record(); });
  }
  outcome.append(fields);
  panel.append(outcome);
}

function render() {
  renderAgenda();
  panel.replaceChildren();
  const index = workshop.sessions.findIndex(day => active === "recap-" + day.id || day.topics.some(topic => topic.id === active));
  const day = workshop.sessions[index];
  const topic = day.topics.find(item => item.id === active);
  if (topic) renderTopic(topic);
  else renderRecap(day, index);
  const all = stops();
  const place = all.indexOf(active);
  const navigation = node("div", undefined, "movement");
  if (place > 0) navigation.append(button("Previous", () => go(all[place - 1])));
  if (place + 1 < all.length) navigation.append(button("Next", () => go(all[place + 1]), "primary"));
  else navigation.append(button("Review Term Sheet", openPreview, "primary"));
  panel.append(navigation);
}

function download(path: string) {
  const anchor = node("a");
  anchor.href = path;
  anchor.download = "";
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
}

const preview = byId<HTMLDialogElement>("preview");
let previewText = "";
async function openPreview() {
  if (!await flush()) return;
  try {
    const response = await fetch("/api/term-sheet");
    if (!response.ok) throw new Error("The Term Sheet could not be loaded.");
    previewText = await response.text();
    byId("preview-text").textContent = previewText;
    preview.showModal();
    byId("close").focus();
  } catch (error) {
    say((error as Error).message, true);
  }
}

async function refreshParticipants() {
  if (!participantMode || participantRefreshing) return;
  const topic = active;
  participantRefreshing = true;
  try {
    const result = await request<{ feedback: Record<string, ParticipantSubmission> }>(
      "/api/participant-mode?topic=" + encodeURIComponent(topic));
    if (topic !== active) return;
    for (const block of panel.querySelectorAll<HTMLElement>("[data-perspective]")) {
      const submitted = result.feedback[block.dataset.perspective ?? ""];
      const badge = block.querySelector<HTMLElement>(".submitted-position")!;
      const note = block.querySelector<HTMLElement>(".submitted-note")!;
      const position = submitted?.position || "";
      const label = position
        ? position[0].toUpperCase() + position.slice(1)
        : submitted?.note ? "No position selected" : "Awaiting submission";
      if (badge.textContent !== label) badge.textContent = label;
      badge.dataset.position = position;
      note.textContent = submitted?.note || "";
      note.hidden = !submitted?.note;
    }
  } catch {
    for (const badge of panel.querySelectorAll<HTMLElement>(".submitted-position")) {
      badge.textContent = "Connection interrupted";
      badge.dataset.position = "";
    }
  } finally {
    participantRefreshing = false;
  }
}

async function publishTopic() {
  try {
    await request("/api/active-topic", { topicId: active.startsWith("recap-") ? null : active });
    await refreshParticipants();
  } catch (error) {
    say("Could not update the participant view. " + (error as Error).message, true);
  }
}

type PairingCode = {
  addData(value: string): void;
  make(): void;
  getModuleCount(): number;
  isDark(row: number, column: number): boolean;
};

function drawPairingCode(canvas: HTMLCanvasElement, url: string) {
  const create = (window as unknown as { qrcode?: (type: number, correction: string) => PairingCode }).qrcode;
  const context = canvas.getContext("2d");
  if (!create || !context) return false;
  const code = create(0, "M");
  code.addData(url);
  code.make();
  const modules = code.getModuleCount();
  const quietZone = 4;
  const pixelSize = 6;
  canvas.width = canvas.height = (modules + quietZone * 2) * pixelSize;
  context.fillStyle = "#fff";
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.fillStyle = "#000";
  for (let row = 0; row < modules; row++) {
    for (let column = 0; column < modules; column++) {
      if (code.isDark(row, column)) {
        context.fillRect((column + quietZone) * pixelSize, (row + quietZone) * pixelSize, pixelSize, pixelSize);
      }
    }
  }
  return true;
}

async function setupParticipants() {
  const mode = await request<{ enabled: boolean }>("/api/participant-mode");
  if (!mode.enabled) return;
  participantMode = true;
  render();
  await publishTopic();
  const dialogue = byId<HTMLDialogElement>("pairing");
  const notice = byId("pairing-status");
  const roles = byId("pairing-roles");
  const clearLinks: Array<() => void> = [];
  for (const person of workshop.perspectives) {
    const row = node("div", undefined, "pairing-link");
    const link = node("a");
    link.hidden = true;
    link.textContent = "Open pairing link";
    link.target = "_blank";
    link.rel = "noreferrer";
    const input = node("input");
    input.hidden = true;
    input.readOnly = true;
    input.setAttribute("aria-label", person.label + " link");
    const qr = node("canvas", undefined, "pairing-qr");
    qr.hidden = true;
    qr.setAttribute("role", "img");
    qr.setAttribute("aria-label", "Pairing QR code for " + person.label);
    let expires = 0;
    const clear = () => {
      clearTimeout(expires);
      qr.hidden = input.hidden = link.hidden = true;
      input.value = "";
      link.removeAttribute("href");
      qr.width = qr.height = 0;
    };
    clearLinks.push(clear);
    row.append(button("Create link for " + person.label, async () => {
      try {
        const result = await request<{ url: string; expires: number }>("/api/participant-invite", { perspective: person.id });
        clear();
        input.value = link.href = result.url;
        link.hidden = input.hidden = false;
        qr.hidden = !drawPairingCode(qr, result.url);
        expires = window.setTimeout(clear, Math.max(0, result.expires * 1000 - Date.now()));
        notice.textContent = qr.hidden
          ? "Copy the link and send it directly to this attendee."
          : "Have this attendee scan the code with their phone’s camera, or send them the link directly.";
      } catch (error) {
        notice.textContent = (error as Error).message;
      }
    }), qr, input, link);
    roles.append(row);
  }
  const access = byId("participants");
  access.hidden = false;
  access.addEventListener("click", () => dialogue.showModal());
  byId("pair-close").addEventListener("click", () => dialogue.close());
  byId("pair-revoke").addEventListener("click", async () => {
    if (!confirm("End all current participant sessions and invalidate unused links?")) return;
    try {
      await request("/api/participant-revoke", {});
      clearLinks.forEach(clear => clear());
      notice.textContent = "Participant access ended. Existing submissions remain available.";
    } catch (error) {
      notice.textContent = (error as Error).message;
    }
  });
  window.setInterval(() => void refreshParticipants(), 1400);
}

async function start() {
  try {
    const data = await request<State & { workshop: Workshop }>("/api/workshop");
    workshop = data.workshop;
    state = data;
    const route = decodeURIComponent(location.hash.slice(1));
    active = stops().includes(route) ? route : stops()[0];
    byId("title").textContent = workshop.title;
    document.title = workshop.title;
    byId("review").textContent = "Review " + workshop.documentTitle;
    saved();
    render();

    byId("save").addEventListener("click", async () => { if (await flush()) saved(); });
    byId("backup").addEventListener("click", async () => { if (await flush()) download("/api/backup"); });
    byId("review").addEventListener("click", openPreview);
    byId("close").addEventListener("click", () => preview.close());
    byId("export").addEventListener("click", () => {
      const url = URL.createObjectURL(new Blob([previewText], { type: "text/markdown;charset=utf-8" }));
      const link = node("a");
      link.href = url;
      link.download = "term-sheet.md";
      document.body.append(link);
      link.click();
      link.remove();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    });
    const restore = byId<HTMLInputElement>("restore-file");
    byId("restore").addEventListener("click", () => restore.click());
    restore.addEventListener("change", async () => {
      const file = restore.files?.[0];
      restore.value = "";
      if (!file || !await flush() || !confirm("Restore this backup? The server will keep a copy of the current state.")) return;
      try {
        const backup = JSON.parse(await file.text());
        state = await request<State>("/api/restore", { revision: state.revision, backup });
        render();
        say("Backup restored");
      } catch (error) {
        say("Restore failed. " + (error as Error).message, true);
      }
    });
    void setupParticipants().catch(error => say((error as Error).message, true));
    window.addEventListener("beforeunload", event => {
      if (pending.size || saving) { event.preventDefault(); event.returnValue = ""; }
    });
  } catch (error) {
    say((error as Error).message, true);
  }
}
void start();
export {};
