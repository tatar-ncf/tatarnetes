const { defineConfig } = require("@playwright/test");

// SITE_URL tests a site that is already served, for example in a cluster.
const served = process.env.SITE_URL;

module.exports = defineConfig({
  testDir: ".",
  timeout: 90_000,
  expect: { timeout: 30_000 },
  workers: 2,
  reporter: "list",
  use: { baseURL: served || "http://127.0.0.1:8765/", trace: "retain-on-failure" },
  webServer: served ? undefined : { command: "python3 -m http.server 8765 --bind 127.0.0.1 --directory ../../_site", url: "http://127.0.0.1:8765/" },
});
