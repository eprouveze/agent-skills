const get = (id) => document.getElementById(id);
const position = get("participant-position");
const note = get("participant-note");
const submit = get("participant-submit");
const latest = get("participant-review");
const conflict = get("participant-conflict");
const card = get("participant-card");
let current;
let local;
let submitting = false;
let refreshing = false;
let requestInProgress = false;
let conflicting = null;
let draftNamespace = "";
async function api(route, data) {
    const result = await fetch(route, data === undefined ? undefined : {
        method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data),
    });
    if (!result.ok) {
        const problem = await result.json().catch(() => ({}));
        throw new Error(problem.error || "Connection to the workshop failed. Retry when you’re connected.");
    }
    return result.json();
}
function status(text, error = false) {
    const element = get("participant-status");
    element.textContent = text;
    element.classList.toggle("error", error);
}
function storageKey(id) {
    return "workshop-participant-draft:" + draftNamespace + ":" + id;
}
function readDraft(id) {
    try {
        return JSON.parse(sessionStorage.getItem(storageKey(id)) ?? "null");
    }
    catch {
        return null;
    }
}
function storeDraft(id, draft) {
    try {
        if (draft)
            sessionStorage.setItem(storageKey(id), JSON.stringify(draft));
        else
            sessionStorage.removeItem(storageKey(id));
    }
    catch {
        // The in-memory draft is still available in this tab.
    }
}
const inMemory = new Map();
function fill(saved) {
    local = saved;
    position.value = local.position;
    note.value = local.note;
}
function markConflict(saved) {
    conflicting = saved;
    latest.hidden = !saved;
    conflict.hidden = !saved;
    conflict.textContent = saved
        ? `Latest saved feedback (${saved.position || "no position"}): ${saved.note || "No comment"}`
        : "";
}
function refreshScreen(view) {
    const before = current?.topic?.id;
    const id = view.topic?.id;
    current = view;
    get("participant-title").textContent = view.title;
    get("participant-role").textContent = view.perspective;
    card.hidden = !view.topic;
    if (!view.topic || !view.feedback || !id) {
        status("Waiting for the facilitator to open a discussion item.");
        return;
    }
    get("participant-topic").textContent = view.topic.title;
    get("participant-question").textContent = view.topic.question;
    const evidence = get("participant-evidence");
    evidence.hidden = !view.topic.participantEvidence;
    evidence.textContent = view.topic.participantEvidence ?? "";
    if (before !== id) {
        const draft = inMemory.get(id) ?? readDraft(id);
        fill(draft ?? view.feedback);
        markConflict(draft && draft.revision !== view.feedback.revision ? view.feedback : null);
        status(draft ? "An unsent draft is ready to review." : "Add your feedback for the facilitator.");
    }
    else if (view.feedback.revision !== local.revision) {
        const draft = inMemory.get(id) ?? readDraft(id);
        if (draft)
            markConflict(view.feedback);
        else {
            fill(view.feedback);
            markConflict(null);
        }
    }
}
async function refresh() {
    if (submitting || requestInProgress)
        return;
    requestInProgress = true;
    try {
        const view = await api("/api/participant-view");
        if (!submitting)
            refreshScreen(view);
        submit.disabled = false;
        if (refreshing && view.topic)
            status("Reconnected. Review or submit your feedback.");
        refreshing = false;
    }
    catch (error) {
        refreshing = true;
        submit.disabled = true;
        status(error.message, true);
    }
    finally {
        requestInProgress = false;
    }
}
function changed() {
    if (!current?.topic || !local)
        return;
    local = { revision: local.revision, position: position.value, note: note.value };
    inMemory.set(current.topic.id, local);
    storeDraft(current.topic.id, local);
    status("Unsubmitted feedback");
}
get("participant-form").addEventListener("input", changed);
get("participant-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!current?.topic || submitting || !local)
        return;
    if (conflicting) {
        status("Review the latest submission before resubmitting your draft.", true);
        return;
    }
    submitting = true;
    submit.disabled = position.disabled = note.disabled = true;
    const topicId = current.topic.id;
    try {
        fill(await api("/api/participant-feedback", { topicId, ...local }));
        inMemory.delete(topicId);
        storeDraft(topicId, null);
        status("Feedback submitted to the facilitator.");
    }
    catch (error) {
        status(error.message, true);
    }
    finally {
        submitting = false;
        submit.disabled = position.disabled = note.disabled = false;
        void refresh();
    }
});
latest.addEventListener("click", () => {
    if (!conflicting)
        return;
    local.revision = conflicting.revision;
    markConflict(null);
    changed();
    status("Review your draft against the saved feedback, then submit if ready.");
});
async function start() {
    const invite = new URLSearchParams(location.hash.slice(1)).get("invite");
    if (invite) {
        history.replaceState(null, "", "/");
        try {
            await api("/api/pair", { token: invite });
            draftNamespace = crypto.randomUUID();
        }
        catch (error) {
            status(error.message, true);
            return;
        }
    }
    try {
        if (draftNamespace)
            sessionStorage.setItem("workshop-draft-namespace", draftNamespace);
        else
            draftNamespace = sessionStorage.getItem("workshop-draft-namespace") || "paired";
    }
    catch {
        draftNamespace ||= "paired";
    }
    await refresh();
    window.setInterval(() => void refresh(), 1800);
}
void start();
export {};
