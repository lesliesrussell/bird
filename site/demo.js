const demo = document.querySelector("#demo");
const rows = [...demo.querySelectorAll("[data-file]")];
const status = document.querySelector("#demo-status");
const marked = new Set();
let current = 2;
let preview = false;

function update(message) {
  rows.forEach((row, index) => {
    row.toggleAttribute("data-current", index === current);
    row.setAttribute("aria-pressed", String(marked.has(index)));
  });
  status.textContent = message ?? (marked.size ? `${marked.size} marked` : "No files marked");
}

function act(action) {
  if (action === "up" || action === "down") {
    current = Math.min(rows.length - 1, Math.max(0, current + (action === "up" ? -1 : 1)));
  } else if (action === "mark" && current > 0) {
    if (marked.has(current)) marked.delete(current);
    else marked.add(current);
  } else if (action === "preview") {
    preview = !preview;
    const targets = marked.size ? [...marked].sort((a, b) => a - b) : current > 0 ? [current] : [];
    if (preview && targets.length) {
      const names = targets.map(index => rows[index].querySelector(".marker + span").textContent);
      update(`Copy preview → ~/backup/ · ${names.join(", ")} · Esc to close`);
      return;
    }
    if (preview) {
      preview = false;
      update("Choose a file or directory to preview copying.");
      return;
    }
  }
  preview = false;
  update();
}

rows.forEach((row, index) => row.addEventListener("click", () => {
  current = index;
  act("mark");
}));

demo.querySelectorAll("[data-action]").forEach(button => {
  button.addEventListener("click", () => act(button.dataset.action));
});

demo.addEventListener("keydown", event => {
  if (event.ctrlKey || event.altKey || event.metaKey) return;
  const action = { ArrowUp: "up", ArrowDown: "down", n: "down", p: "up", m: "mark", C: "preview" }[event.key];
  if (action) {
    event.preventDefault();
    act(action);
  } else if (event.key === "Escape" && preview) {
    event.preventDefault();
    preview = false;
    update();
  }
});

document.querySelector("#copy").addEventListener("click", async event => {
  const button = event.currentTarget;
  const commands = document.querySelector("#build-commands");
  try {
    await navigator.clipboard.writeText(commands.textContent);
    button.textContent = "Copied";
  } catch {
    const range = document.createRange();
    range.selectNodeContents(commands);
    window.getSelection().removeAllRanges();
    window.getSelection().addRange(range);
    button.textContent = "Selected";
  }
  setTimeout(() => { button.textContent = "Copy"; }, 1500);
});

update();
