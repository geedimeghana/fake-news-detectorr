/* The browser engine must give the same probability as scikit-learn. */
const { createEngine } = require("../web/engine.js");
const engine = createEngine(require("../model/model.json"));
const ref = require("./reference.json");
const worst = Math.max(...ref.map(r => Math.abs(engine.predict(r.text).pFake - r.p)));
console.log(`checked ${ref.length} articles, largest difference ${worst.toExponential(2)}`);
process.exit(worst < 1e-3 ? 0 : 1);
