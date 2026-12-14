const form = document.getElementById("lookup-form");
const input = document.getElementById("word");
const submit = document.getElementById("submit");
const message = document.getElementById("message");
const result = document.getElementById("result");
const guideBody = document.getElementById("guide-body");

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text != null) node.textContent = text;
  return node;
}

function showMessage(text) {
  message.hidden = !text;
  message.textContent = text || "";
}

function rateCell(zipf, rate) {
  if (zipf <= 0) return "not in the list";
  return rate;
}

function renderGuide(data, activeName) {
  guideBody.replaceChildren();
  const scaleTitle = el("h2", null, "The Zipf scale");
  const scale = el("p", null, data.scale);
  const sourceTitle = el("h2", null, "Where the number comes from");
  const sources = el("p", null, data.sources);
  const meanTitle = el("h2", null, "What each category means");
  const list = el("ul", "meanings");
  for (const item of data.meanings) {
    const li = el("li");
    li.dataset.category = item.name;
    if (item.name === activeName || item.active) li.classList.add("is-active");
    const name = el("span", "name", item.name);
    li.append(name, document.createTextNode(item.text));
    list.append(li);
  }
  const thresholds = el(
    "p",
    "thresholds",
    `Lines in config.py: Learn at Zipf ${Number(data.learn_min_zipf).toFixed(1)} or above, Recognise from ${Number(data.recognise_min_zipf).toFixed(1)} up to that line, Skip below ${Number(data.recognise_min_zipf).toFixed(1)}.`
  );
  guideBody.append(scaleTitle, scale, sourceTitle, sources, meanTitle, list, thresholds);
}

function renderResult(data) {
  result.hidden = false;
  result.dataset.category = data.category;
  result.replaceChildren();

  const typed = el("p", "typed");
  typed.append(
    document.createTextNode("You typed: "),
    el("strong", null, data.original),
    document.createTextNode(" → searched: "),
    el("strong", null, data.lemma)
  );

  const verdict = el("div", "verdict");
  verdict.dataset.category = data.category;
  const meaning = data.meanings.find((item) => item.name === data.category);
  verdict.append(
    el("p", "verdict-name", data.category),
    el("p", "verdict-meaning", meaning ? meaning.text : "")
  );

  const table = el("table", "scores");
  const head = document.createElement("thead");
  const headRow = document.createElement("tr");
  for (const label of ["Form", "Zipf", "How often"]) {
    headRow.append(el("th", null, label));
  }
  head.append(headRow);

  const body = document.createElement("tbody");
  const sameForm = data.normalized === data.lemma;
  const rows = [
    ["Typed form", data.normalized, data.zipf_surface, data.rate_surface],
    ["Base form", data.lemma, data.zipf_lemma, data.rate_lemma],
  ];
  for (const [label, formName, zipf, rate] of rows) {
    const tr = document.createElement("tr");
    const markUsed = sameForm ? label === "Base form" : formName === data.used_form;
    if (markUsed) tr.classList.add("is-used");
    const formCell = el("td");
    formCell.append(document.createTextNode(`${label}: ${formName}`));
    if (markUsed) formCell.append(el("span", "used-mark", "used"));
    tr.append(
      formCell,
      el("td", "zipf", Number(zipf).toFixed(2)),
      el("td", null, rateCell(zipf, rate))
    );
    body.append(tr);
  }
  table.append(head, body);

  const stepsTitle = el("h2", null, "What the page did");
  const steps = el("ol", "steps");
  for (const step of data.steps) {
    const li = document.createElement("li");
    const titleWrap = el("div");
    titleWrap.append(el("span", "step-title", step.title));
    li.append(el("span", "step-n", String(step.n)), titleWrap, el("p", "step-detail", step.detail));
    steps.append(li);
  }

  const panel = el("div", "panel");
  panel.append(
    el("h2", null, "Why this category"),
    el("p", null, data.why),
    el("h2", null, "The Zipf scale"),
    el("p", null, data.scale),
    el("h2", null, "Where the number comes from"),
    el("p", null, data.sources),
    el("h2", null, "What each category means")
  );
  const meanings = el("ul", "meanings");
  for (const item of data.meanings) {
    const li = el("li");
    li.dataset.category = item.name;
    if (item.active) li.classList.add("is-active");
    li.append(el("span", "name", item.name), document.createTextNode(item.text));
    meanings.append(li);
  }
  panel.append(meanings);

  result.append(typed, verdict, table, stepsTitle, steps, panel);
  document.getElementById("guide").hidden = true;
  result.scrollIntoView({ behavior: "smooth", block: "nearest" });
}

async function loadGuide() {
  try {
    const response = await fetch("/api/meta");
    if (!response.ok) throw new Error("meta failed");
    renderGuide(await response.json(), null);
  } catch {
    guideBody.replaceChildren(el("p", null, "The scale could not be loaded. Is the server running?"));
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const word = input.value;
  showMessage("");
  submit.disabled = true;
  submit.textContent = "Checking…";
  try {
    const response = await fetch("/api/lookup", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ word }),
    });
    const payload = await response.json();
    if (!response.ok) {
      const detail = payload.detail || "That word could not be checked.";
      result.hidden = true;
      document.getElementById("guide").hidden = false;
      showMessage(typeof detail === "string" ? detail : "That word could not be checked.");
      return;
    }
    renderResult(payload);
  } catch {
    showMessage("The checker did not respond. Leave this page open and make sure the server is still running.");
  } finally {
    submit.disabled = false;
    submit.textContent = "Check";
    input.focus({ preventScroll: true });
  }
});

loadGuide();
input.focus();
