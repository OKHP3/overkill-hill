// Generated maps use strict Mermaid rendering and links from the visible outline.
import mermaid from "/assets/vendor/mermaid/mermaid.esm.min.mjs";

const diagrams = [...document.querySelectorAll(".universe-diagram")];
const sources = new Map(diagrams.map((element) => [element, element.textContent]));
const revealedPositions = new WeakMap();
const focusGap = 6; // Outline, offset and one pixel of clearance.
const compactViewport = window.matchMedia("(max-width: 360px)");
let sequence = 0;
let pending = Promise.resolve();

async function nodeId(url) {
  const bytes = new TextEncoder().encode(url);
  const hash = await crypto.subtle.digest("SHA-256", bytes);
  return "n" + [...new Uint8Array(hash)].map((value) => value.toString(16).padStart(2, "0")).join("").slice(0, 16);
}

function configure() {
  const styles = getComputedStyle(document.documentElement);
  const token = (key, fallback) => styles.getPropertyValue(key).trim() || fallback;
  mermaid.initialize({
    layout: "dagre",
    look: "classic",
    startOnLoad: false,
    securityLevel: "strict",
    theme: "base",
    themeVariables: {
      primaryColor: token("--mermaid-primary-color", "#111827"),
      primaryTextColor: token("--mermaid-primary-text-color", "#e5e7eb"),
      primaryBorderColor: token("--mermaid-primary-border-color", "#c46a2c"),
      lineColor: token("--mermaid-line-color", "#c46a2c"),
    },
    flowchart: {useMaxWidth: true, htmlLabels: false, wrappingWidth: 180},
  });
}

function applyDiagramWidth(element, view = element.querySelector("svg")) {
  if (!view) return;
  const minimumWidth = compactViewport.matches ? 0 : 720;
  view.style.width = Math.max(minimumWidth, view.viewBox.baseVal.width) + "px";
}

function revealNode(link) {
  if (!link) return;
  link.scrollIntoView({behavior: "instant", block: "nearest", inline: "nearest"});

  // A wrapped announcement can extend past the page's scroll padding.
  const header = document.querySelector(".site-header");
  const sticky = header && getComputedStyle(header).position === "sticky";
  const edge = sticky ? header.getBoundingClientRect().bottom : 0;
  const box = link.getBoundingClientRect();
  const top = Math.floor(box.top - focusGap - edge);
  const bottom = Math.ceil(box.bottom + focusGap - window.innerHeight);
  if (box.height + 2 * focusGap <= window.innerHeight - edge && (top < 0 || bottom > 0)) {
    window.scrollBy({top: top < 0 ? top : bottom, behavior: "instant"});
  }
  const panel = link.closest(".universe-diagram");
  // Firefox can leave the outline beyond the panel after the SVG shrinks.
  const bounds = panel.getBoundingClientRect();
  const start = bounds.left + panel.clientLeft;
  const left = Math.floor(box.left - focusGap - start);
  const right = Math.ceil(box.right + focusGap - start - panel.clientWidth);
  if (box.width + 2 * focusGap <= panel.clientWidth && (left < 0 || right > 0)) {
    panel.scrollLeft += left < 0 ? left : right;
  }
  revealedPositions.set(link, {
    y: window.scrollY, x: panel.scrollLeft, width: panel.clientWidth, top: bounds.top + window.scrollY,
  });
}

function panelMoved(panel, position) {
  return Math.abs(panel.getBoundingClientRect().top + window.scrollY - position.top) > 1;
}

// Only a scroll in a stable panel should cancel focus tracking. During reflow
// the browser can move the page or clamp a pan to the new scroll range.
document.addEventListener("scroll", ({target}) => {
  const link = document.activeElement;
  const position = revealedPositions.get(link);
  if (!position) return;
  const panel = link.closest(".universe-diagram");
  if (panel.clientWidth !== position.width || panelMoved(panel, position)) return;
  if ((target === document && window.scrollY !== position.y)
    || (target === panel && panel.scrollLeft !== position.x)) {
    revealedPositions.delete(link);
  }
}, true);

// A width change can move a focused node even on the same side of the compact breakpoint.
function maintainFocus() {
  const link = document.activeElement;
  const position = revealedPositions.get(link);
  if (!position) return;
  const panel = link.closest(".universe-diagram");
  // A resize can arrive before the reader's scroll event. Check whether
  // wrapping content actually moved the panel within the document.
  if ((window.scrollY === position.y || panelMoved(panel, position))
    && (panel.clientWidth !== position.width || panel.scrollLeft === position.x)) {
    revealNode(link);
  }
}

window.addEventListener("resize", maintainFocus);
// The panel can settle after the viewport and media query change.
if (typeof ResizeObserver === "function") {
  const observer = new ResizeObserver((entries) => {
    if (entries.some(({target}) => target.contains(document.activeElement))) maintainFocus();
  });
  diagrams.forEach((panel) => observer.observe(panel));
}

async function renderVisible() {
  configure();
  for (const element of diagrams) {
    if (!element.closest("details")?.open || element.dataset.rendered) continue;
    try {
      const focusedLink = document.activeElement?.closest(".universe-diagram svg a[href]");
      const restoreFocus = focusedLink && element.contains(focusedLink)
        ? {href: focusedLink.getAttribute("href"), label: focusedLink.getAttribute("aria-label")}
        : null;
      const {svg} = await mermaid.render("universe-render-" + sequence++, sources.get(element));
      element.innerHTML = svg;
      const view = element.querySelector("svg");
      // Mermaid 13 marks its SVG role="img", which would hide the node links
      // from assistive technology.
      view.setAttribute("role", "graphics-document document");
      view.setAttribute("aria-label", element.closest("details").querySelector("summary").textContent);
      // Preserve readable labels on phones; the diagram scrolls inside its panel.
      element.style.overflowX = "auto";
      element.style.maxWidth = "100%";
      applyDiagramWidth(element, view);
      view.style.maxWidth = "none";
      view.style.height = "auto";
      for (const link of element.closest("details").querySelectorAll("li a[href]")) {
        const target = new URL(link.getAttribute("href"), "https://overkillhill.com/");
        if (target.origin !== "https://overkillhill.com" || target.username || target.password) continue;
        const id = await nodeId(target.href);
        const node = [...view.querySelectorAll("g.node")].find((item) => item.dataset.id === id);
        if (!node) continue;
        const anchor = document.createElementNS("http://www.w3.org/2000/svg", "a");
        anchor.setAttribute("href", target.pathname + target.hash);
        anchor.setAttribute("aria-label", link.textContent);
        anchor.setAttribute("tabindex", "0");
        anchor.style.scrollMargin = `${focusGap}px`;
        while (node.firstChild) anchor.append(node.firstChild);
        node.append(anchor);
      }
      element.dataset.rendered = "true";
      element.hidden = false;
      if (restoreFocus) {
        const replacement = [...view.querySelectorAll("a[href]")].find((anchor) => (
          anchor.getAttribute("href") === restoreFocus.href
          && anchor.getAttribute("aria-label") === restoreFocus.label
        ));
        if (replacement) {
          replacement.focus({preventScroll: true});
          revealNode(replacement);
        }
      }
    } catch (error) {
      element.textContent = "The diagram is unavailable. Use the page links below.";
      element.hidden = false;
      console.error("Universe diagram rendering failed", error);
    }
  }
}

function enqueue() {
  pending = pending.then(renderVisible).catch((error) => {
    console.error("Universe diagram queue failed", error);
  });
}
document.querySelector(".universe-generated")?.addEventListener("focusin", (event) => {
  const link = event.target.closest?.(".universe-diagram svg a[href]");
  revealNode(link);
});
compactViewport.addEventListener("change", () => {
  diagrams.forEach((element) => applyDiagramWidth(element));
  const focusedLink = document.activeElement?.closest(".universe-diagram svg a[href]");
  if (revealedPositions.has(focusedLink)) revealNode(focusedLink);
});
document.querySelectorAll(".universe-generated details").forEach((details) => details.addEventListener("toggle", enqueue));
new MutationObserver(() => {
  diagrams.forEach((element) => { element.removeAttribute("data-rendered"); });
  enqueue();
}).observe(document.documentElement, {attributes: true, attributeFilter: ["data-theme", "data-color-scheme"]});
enqueue();
