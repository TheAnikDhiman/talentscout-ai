const fs = require("node:fs");
const esbuild = require("esbuild");
esbuild.buildSync({
  entryPoints: ["src/main.jsx"],
  bundle: true,
  nodePaths: process.env.NODE_PATH
    ? process.env.NODE_PATH.split(require("node:path").delimiter)
    : [],
  minify: true,
  outfile: "dist/app.js",
  define: { "process.env.NODE_ENV": '"production"' },
  legalComments: "eof",
  target: "es2020",
});
fs.copyFileSync("src/index.html", "dist/index.html");
