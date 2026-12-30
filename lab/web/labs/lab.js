"use strict";

const $ = (id) => document.getElementById(id);
const store = "tatarnetes-labs-done";
const worker = new Worker("worker.js");
const waiting = new Map();
let calls = 0;
let exercises = [];
let current = null;
let busy = false;
let history = [];
let at = 0;

worker.onmessage = ({ data }) => {
  const call = waiting.get(data.id);
  if (!call) return;
  if (data.bytes) return call.output(data.bytes);
  waiting.delete(data.id);
  if ("error" in data) call.reject(new Error(data.error));
  else call.resolve(data.value);
};
worker.onerror = (e) => say(`The labs did not start: ${e.message}`, "fail");

const lab = (call, args = [], output) =>
  new Promise((resolve, reject) => {
    waiting.set(++calls, { resolve, reject, output });
    worker.postMessage({ id: calls, call, args });
  });

// The terminal: lines of text with the colours of ANSI sequences, "\r" and
// "erase line", which is all that ayda uses.
const colours = { 30: "#8a948c", 31: "#ff8078", 32: "#7ddc9a", 33: "#f3cf62", 34: "#8db8ff", 35: "#e0a0f0", 36: "#7fdde0", 37: "#ffffff" };

class Screen {
  constructor(element) {
    this.element = element;
    this.decoder = new TextDecoder();
    this.clear();
  }

  clear() {
    this.element.replaceChildren();
    this.pending = "";
    this.style = {};
    this.line = null;
  }

  newLine() {
    this.line = document.createElement("div");
    this.element.append(this.line);
  }

  write(text) {
    let s = this.pending + text;
    this.pending = "";
    const cut = s.match(/\x1b(\[[0-9;?]*)?$/);
    if (cut) {
      this.pending = cut[0];
      s = s.slice(0, cut.index);
    }
    for (const part of s.split(/(\x1b\[[0-9;?]*[A-Za-z]|\r?\n|\r)/)) {
      if (part === "") continue;
      if (part === "\n" || part === "\r\n") {
        if (!this.line) this.newLine();
        this.line = null;
      } else if (part === "\r" || part.endsWith("K") && part[0] === "\x1b") this.line?.replaceChildren();
      else if (part[0] === "\x1b") this.sequence(part);
      else this.text(part);
    }
    this.element.scrollTop = this.element.scrollHeight;
  }

  sequence(part) {
    if (!part.endsWith("m")) return;
    for (const code of part.slice(2, -1).split(";").map(Number)) {
      if (code === 0) this.style = {};
      else if (code === 1) this.style.fontWeight = "650";
      else if (code === 2) this.style.opacity = ".7";
      else if (colours[code % 60]) this.style.color = colours[code % 60];
    }
  }

  text(part) {
    if (!this.line) this.newLine();
    const span = document.createElement("span");
    Object.assign(span.style, this.style);
    span.textContent = part;
    this.line.append(span);
    this.line.classList.toggle("art", /[◆◇╱╲‾]| {8}|\\_|_{5}/.test(this.line.textContent));
  }

  typed(command) {
    this.line = null;
    this.newLine();
    this.line.className = "typed";
    this.line.textContent = `$ ${command}`;
    this.line = null;
  }
}

const screen = new Screen($("screen"));

const say = (text, kind = "") => {
  $("result").textContent = text;
  $("result").className = kind;
};

// inline turns `code` into <code>.
const inline = (element, text) => {
  element.replaceChildren(...text.split("`").map((part, i) => {
    if (i % 2 === 0) return document.createTextNode(part);
    const code = document.createElement("code");
    code.textContent = part;
    return code;
  }));
};

const done = () => {
  try {
    return JSON.parse(localStorage.getItem(store)) ?? [];
  } catch {
    return [];
  }
};

const list = () => {
  const finished = done();
  $("exercises").replaceChildren(...exercises.map((e) => {
    const link = document.createElement("a");
    link.href = `#${e.id}`;
    link.textContent = e.title;
    if (e === current) link.setAttribute("aria-current", "page");
    const item = document.createElement("li");
    item.append(link);
    item.classList.toggle("done", finished.includes(e.id));
    return item;
  }));
};

const lock = (state) => {
  busy = state;
  for (const id of ["complete", "enter", "check", "reset"]) $(id).disabled = state;
  $("line").disabled = false;
  $("line").readOnly = state;
  $("screen").setAttribute("aria-busy", String(state));
};

const open = async (id) => {
  current = exercises.find((e) => e.id === id) ?? exercises[0];
  lock(true);
  document.title = `${current.title} · Tatarnetes labs`;
  $("title").textContent = current.title;
  inline($("goal"), current.goal);
  $("steps").replaceChildren(...current.steps.map((s) => {
    const item = document.createElement("li");
    inline(item, s);
    return item;
  }));
  list();
  say("");
  $("candidates").textContent = "";
  $("line").value = "";
  screen.clear();
  const text = await lab("open", [current.id]);
  $("editor").hidden = !current.file;
  $("filename").textContent = current.file ?? "";
  $("file").value = text;
  lock(false);
};

const save = () => (current.file ? lab("write", [current.file, $("file").value]) : Promise.resolve());

const run = async (command) => {
  lock(true);
  say("");
  $("candidates").textContent = "";
  screen.typed(command);
  history = [...history.filter((h) => h !== command), command];
  at = history.length;
  try {
    if (command === "clear") screen.clear();
    else {
      await save();
      await lab("run", [command], (bytes) => screen.write(screen.decoder.decode(bytes, { stream: true })));
    }
  } catch (err) {
    screen.write(`${err.message}\n`);
  }
  lock(false);
};

const common = (words) => {
  let prefix = words[0];
  for (const w of words) while (!w.startsWith(prefix)) prefix = prefix.slice(0, -1);
  return prefix;
};

const complete = async () => {
  const line = $("line").value;
  const words = await lab("complete", [line]);
  if (words.length === 0) return;
  const last = line.match(/\S*$/)[0];
  const head = line.slice(0, line.length - last.length);
  if (words.length === 1) $("line").value = `${head}${words[0]} `;
  else {
    const prefix = common(words);
    if (prefix.length > last.length) $("line").value = head + prefix;
  }
  $("candidates").textContent = words.length > 1 ? words.join("  ") : "";
};

$("prompt").addEventListener("submit", (e) => {
  e.preventDefault();
  const command = $("line").value.trim();
  if (busy || command === "") return;
  $("line").value = "";
  run(command);
});

$("line").addEventListener("keydown", (e) => {
  if (e.key === "Tab" && !e.shiftKey && $("line").value.trim() !== "") {
    e.preventDefault();
    if (!busy) complete();
  } else if (e.key === "ArrowUp" || e.key === "ArrowDown") {
    e.preventDefault();
    at = Math.min(history.length, Math.max(0, at + (e.key === "ArrowUp" ? -1 : 1)));
    $("line").value = history[at] ?? "";
  }
});

$("complete").addEventListener("click", async () => {
  await complete();
  $("line").focus();
});

$("check").addEventListener("click", async () => {
  try {
    await lab("check");
    say("Done.", "pass");
    localStorage.setItem(store, JSON.stringify([...new Set([...done(), current.id])]));
    list();
  } catch (err) {
    say(`Not yet: ${err.message}.`, "fail");
  }
});

$("reset").addEventListener("click", () => open(current.id));
window.addEventListener("hashchange", () => open(location.hash.slice(1)));

lab("load")
  .then((loaded) => {
    exercises = loaded;
    return open(location.hash.slice(1));
  })
  .catch((err) => {
    $("title").textContent = "The labs did not start";
    say(err.message, "fail");
  });
