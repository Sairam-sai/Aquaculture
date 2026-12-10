// Shared header and footer for every AquaSustain Systems page.
const SECTIONS = [
  { path: "/count",    num: 1, title: "Shrimp Counting",    ready: false,
    text: "Count the shrimps in a photo of the tray or the pond." },
  { path: "/disease",  num: 2, title: "Disease Detection",  ready: true,
    text: "Finds every shrimp on the feeding tray and marks it healthy, white spot, red head or black head." },
  { path: "/aerator",  num: 3, title: "Aerator Monitoring", ready: false,
    text: "Checks whether each aerator in the pond is working." },
  { path: "/predator", num: 4, title: "Predator Detection", ready: false,
    text: "Spots birds and other predators in or around the pond." },
];

(function renderLayout() {
  const here = location.pathname.replace(/\/$/, "") || "/";
  const links = [{ path: "/", title: "Home" }, ...SECTIONS]
    .map((s) => `<a href="${s.path}"${s.path === here ? ' class="active"' : ""}>${s.title}</a>`).join("");
  document.body.insertAdjacentHTML("afterbegin", `
<header class="topbar"><div class="inner">
  <a class="logo" href="/">
    <svg viewBox="0 0 32 32" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M3 20c4-4 8-4 13 0s9 4 13 0"/><path d="M3 26c4-4 8-4 13 0s9 4 13 0"/><path d="M10 12c2-5 10-6 13-1-3 4-10 4-13 1z" fill="#fff" stroke="none"/></svg>
    AquaSustain Systems
  </a>
  <nav>${links}</nav>
</div></header>`);
  // The footer waits until the rest of the page exists, so it lands at the bottom.
  document.addEventListener("DOMContentLoaded", () => document.body.insertAdjacentHTML("beforeend",
    `<footer>&copy; ${new Date().getFullYear()} AquaSustain Systems &middot; Smart shrimp pond monitoring</footer>`));
})();
