// Presentational behaviour only: collapsible sections and the custom answer-mode menu.
// popup.ts keeps owning all application logic and still talks to the hidden #policy-select.

function setSection(sec: HTMLElement, open: boolean): void {
  sec.dataset.open = String(open);
  sec.querySelector(".sec-head")?.setAttribute("aria-expanded", String(open));
}

document.querySelectorAll<HTMLElement>(".sec").forEach((sec) => {
  const head = sec.querySelector<HTMLButtonElement>(".sec-head");
  head?.addEventListener("click", () => setSection(sec, sec.dataset.open !== "true"));
});

// Connection: collapsed when connected, expanded when something needs attention.
const connectionSec = document.getElementById("sec-connection") as HTMLElement;
const backendDot = document.getElementById("backend-dot") as HTMLElement;
new MutationObserver(() => {
  if (backendDot.classList.contains("active")) {
    setSection(connectionSec, false);
  } else if (backendDot.classList.contains("error") || backendDot.classList.contains("warn")) {
    setSection(connectionSec, true);
  }
}).observe(backendDot, { attributes: true, attributeFilter: ["class"] });

// Answer mode dropdown
const select = document.getElementById("policy-select") as HTMLSelectElement;
const menu = document.getElementById("policy-menu") as HTMLElement;
const menuBtn = document.getElementById("policy-menu-btn") as HTMLButtonElement;
const menuList = document.getElementById("policy-menu-list") as HTMLElement;
const menuLabel = document.getElementById("policy-menu-label") as HTMLElement;
const policySummary = document.getElementById("policy-summary") as HTMLElement;

const OPTIONS: { value: string; name: string; desc: string }[] = [
  { value: "automatic", name: "Automatic", desc: "Uses your documents, falls back to general knowledge." },
  { value: "document_only", name: "Document only", desc: "Answers only from documents, otherwise abstains." },
  { value: "general_only", name: "General only", desc: "Ignores documents entirely." },
];

const TICK =
  '<svg class="tick" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3.5 8.5l3 3 6-7" /></svg>';

const optEls: HTMLElement[] = OPTIONS.map((o) => {
  const li = document.createElement("li");
  li.className = "menu-opt";
  li.setAttribute("role", "option");
  li.dataset.value = o.value;
  li.tabIndex = -1;
  li.innerHTML = `<div class="opt-name"><span></span>${TICK}</div><div class="opt-desc"></div>`;
  (li.querySelector(".opt-name span") as HTMLElement).textContent = o.name;
  (li.querySelector(".opt-desc") as HTMLElement).textContent = o.desc;
  menuList.appendChild(li);
  return li;
});

let activeIdx = 0;

function syncFromSelect(): void {
  const idx = Math.max(0, OPTIONS.findIndex((o) => o.value === select.value));
  optEls.forEach((el, i) => el.setAttribute("aria-selected", String(i === idx)));
  menuLabel.textContent = OPTIONS[idx].name;
  policySummary.textContent = OPTIONS[idx].name;
}

// popup.ts assigns select.value programmatically (no change event), so mirror it.
const proto = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value");
if (proto && proto.get && proto.set) {
  const nativeGet = proto.get;
  const nativeSet = proto.set;
  Object.defineProperty(select, "value", {
    configurable: true,
    get() {
      return nativeGet.call(this);
    },
    set(v: string) {
      nativeSet.call(this, v);
      syncFromSelect();
    },
  });
}

function setActive(i: number): void {
  activeIdx = (i + OPTIONS.length) % OPTIONS.length;
  optEls.forEach((el, n) => el.classList.toggle("active", n === activeIdx));
  optEls[activeIdx].focus();
}

function openMenu(): void {
  menu.dataset.open = "true";
  menuBtn.setAttribute("aria-expanded", "true");
  const cur = Math.max(0, OPTIONS.findIndex((o) => o.value === select.value));
  setActive(cur);
}

function closeMenu(refocus: boolean): void {
  menu.dataset.open = "false";
  menuBtn.setAttribute("aria-expanded", "false");
  optEls.forEach((el) => el.classList.remove("active"));
  if (refocus) menuBtn.focus();
}

function pick(i: number): void {
  const value = OPTIONS[i].value;
  closeMenu(true);
  if (select.value !== value) {
    select.value = value;
    select.dispatchEvent(new Event("change", { bubbles: true }));
  }
}

menuBtn.addEventListener("click", () => {
  if (menu.dataset.open === "true") closeMenu(false);
  else openMenu();
});

menuBtn.addEventListener("keydown", (e) => {
  if (e.key === "ArrowDown" || e.key === "ArrowUp") {
    e.preventDefault();
    openMenu();
  }
});

optEls.forEach((el, i) => {
  el.addEventListener("click", () => pick(i));
  el.addEventListener("mousemove", () => {
    if (activeIdx !== i) setActive(i);
  });
});

menuList.addEventListener("keydown", (e) => {
  switch (e.key) {
    case "ArrowDown":
      e.preventDefault();
      setActive(activeIdx + 1);
      break;
    case "ArrowUp":
      e.preventDefault();
      setActive(activeIdx - 1);
      break;
    case "Home":
      e.preventDefault();
      setActive(0);
      break;
    case "End":
      e.preventDefault();
      setActive(OPTIONS.length - 1);
      break;
    case "Enter":
    case " ":
      e.preventDefault();
      pick(activeIdx);
      break;
    case "Escape":
      e.preventDefault();
      closeMenu(true);
      break;
    case "Tab":
      closeMenu(false);
      break;
  }
});

document.addEventListener("click", (e) => {
  if (menu.dataset.open === "true" && !menu.contains(e.target as Node)) closeMenu(false);
});

select.addEventListener("change", syncFromSelect);
syncFromSelect();
