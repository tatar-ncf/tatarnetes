// Runs the labs outside of the page's thread, so that a long race of
// deployments does not freeze the page.
importScripts("wasm_exec.js");

const ready = new Promise((resolve) => { self.labReady = resolve; });

const load = async () => {
  const go = new Go();
  const [module, project] = await Promise.all([
    fetch("lab.wasm").then((r) => ok(r).arrayBuffer()).then((b) => WebAssembly.instantiate(b, go.importObject)),
    fetch("project.json").then((r) => ok(r).text()),
  ]);
  go.run(module.instance);
  const api = await ready;
  return { api, exercises: await api.load(project) };
};

const ok = (r) => {
  if (!r.ok) throw new Error(`${r.url}: ${r.status}`);
  return r;
};

const loaded = load();

self.onmessage = async ({ data: { id, call, args } }) => {
  try {
    const { api, exercises } = await loaded;
    let value = exercises;
    if (call === "run") value = await api.run(args[0], (bytes) => self.postMessage({ id, bytes }));
    else if (call !== "load") value = await api[call](...args);
    self.postMessage({ id, value });
  } catch (err) {
    self.postMessage({ id, error: err.message });
  }
};
