// Custom ESLint rule: every `${...}` in a template literal that builds HTML must be provably safe.
// The card builds HTML as strings, so one missing esc() on a room, preset or entity name is an XSS.
// A value is safe when it is: a number or boolean literal, esc(...), a number formatter or other
// name on SAFE_CALLS, a method on SAFE_METHODS (an HTML builder, which escapes inside itself),
// `.join(...)` of an array (its templates are checked where they are built), a nested template literal
// whose values are safe, or a ternary / `||` / `&&` / `??` whose results are all safe.
// Anything else (a plain variable, a property) fails: wrap it in esc(), or, when it is known to be
// safe (a number, a fixed class name), add it to SAFE_NAMES below with a comment saying why.
// Local helpers audited to return a number, fixed text or HTML that escapes inside itself.
const SAFE_CALLS = new Set([
  "esc",
  "fmt",
  "degrees",
  "pad",
  "hhmm",
  "hm",
  "pct",
  "dayPct",
  "plural",
  "dayTime",
  "duration",
  "linePath",
  "blockTimesHtml",
  "byHtml",
  "listPointsHtml",
  "comingHtml",
  "zoomBarHtml",
  "at",
  "btn",
  "name",
  "t",
  "laterTime",
  "past",
  "why",
]);
// Identifiers that only ever hold fixed strings or numbers computed in the card, never user text.
// Variables that hold finished HTML, built (and escaped) from templates this rule also checks.
const SAFE_NAMES = new Set([
  "bars",
  "rows",
  "cells",
  "paths",
  "bands",
  "flagRows",
  "wouldRows",
  "lanes",
  "over",
  "detail",
  "lines",
  "html",
  "STYLE",
  "OVERVIEW_STYLE",
  "rooms",
  "lab",
  "editor",
  "body",
  "axis",
  "area",
  "dots",
  "note",
  "spans",
  "head",
  "hold",
  "label",
  "value",
]);
// Methods that return finished, already escaped HTML (or a number or fixed string).
const SAFE_METHODS = new Set([
  "_head",
  "_opt",
  "_dset",
  "_bars",
  "_edBar",
  "_burnFact",
  "_condFact",
  "_spreadFact",
  "_learnNow",
  "_learnProgress",
  "_learnModels",
  "_learnLine",
  "_learnBar",
  "_shadowHouse",
  "_shadowReadiness",
  "_shadowToday",
  "_shadowRoom",
  "_shadowWould",
  "_roomChipsHtml",
  "_boilerPeriods",
]);

const looksLikeHtml = (tpl) => tpl.quasis.some((q) => q.value.raw.includes("<"));

function calleeName(call) {
  const c = call.callee;
  if (c.type === "Identifier") return c.name;
  if (c.type === "MemberExpression" && !c.computed && c.property.type === "Identifier") {
    return c.property.name;
  }
  return null;
}

function isSafe(node) {
  switch (node.type) {
    case "Literal":
      return true; // written by the author, never user text
    case "TemplateLiteral":
      // An HTML template is reported on its own; don't report it twice.
      return looksLikeHtml(node) || node.expressions.every(isSafe);
    case "ConditionalExpression":
      return isSafe(node.consequent) && isSafe(node.alternate);
    case "LogicalExpression":
      return isSafe(node.right) && (node.operator === "&&" || isSafe(node.left));
    case "UnaryExpression":
      return node.operator !== "void"; // numbers, booleans, or the type name
    case "BinaryExpression":
      // Arithmetic and comparisons give numbers or booleans; `+` may join strings.
      return node.operator === "+" ? isSafe(node.left) && isSafe(node.right) : true;
    case "MemberExpression":
      return !node.computed && (node.property.name === "length" || node.property.name === "size");
    case "Identifier":
      return SAFE_NAMES.has(node.name);
    case "CallExpression":
      return isSafeCall(node);
    default:
      return false;
  }
}

function isSafeCall(node) {
  const name = calleeName(node);
  // An array of strings; each string was built from a template this rule checks.
  if (name === "join") return true;
  if (name === "toFixed") return true;
  if (name === null) return false;
  if (node.callee.type === "Identifier") return SAFE_CALLS.has(name);
  return SAFE_METHODS.has(name) || /^_[a-z][A-Za-z]*Html$/.test(name);
}

export default {
  meta: {
    type: "problem",
    docs: { description: "Require every value interpolated into an HTML template to be escaped." },
    messages: {
      unescaped: "Unescaped value in an HTML template: wrap it in esc(...) (or use a number formatter / HTML builder).",
    },
    schema: [],
  },
  create(context) {
    return {
      TemplateLiteral(node) {
        if (node.parent.type === "TaggedTemplateExpression" || !looksLikeHtml(node)) return;
        for (const expr of node.expressions) {
          if (!isSafe(expr)) context.report({ node: expr, messageId: "unescaped" });
        }
      },
    };
  },
};
