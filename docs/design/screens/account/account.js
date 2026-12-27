/* Example behaviour for register and sign in. Nothing typed here is sent. */
const form = document.querySelector("form");
const password = document.querySelector("#password");
const show = document.querySelector(".secret button");

show.addEventListener("click", () => {
  const visible = password.type === "password";
  password.type = visible ? "text" : "password";
  show.textContent = visible ? "Hide" : "Show";
  show.setAttribute("aria-pressed", String(visible));
});

form.addEventListener("submit", (event) => {
  event.preventDefault();
  location.href = form.dataset.next;
});

const examples = {
  errors: { name: "", email: "you@example", password: "too-short" },
  creating: { name: "Sam", email: "you@example.com", password: "a short sentence works" },
  wrong: { email: "you@example.com", password: "a short sentence works" },
  "signing-in": { email: "you@example.com", password: "a short sentence works" },
};
examples.unreachable = examples.creating;

document.addEventListener("statechange", ({ detail }) => {
  for (const input of form.querySelectorAll("input")) {
    input.value = examples[detail]?.[input.id] ?? "";
    input.setAttribute("aria-invalid", String(detail === "errors"));
  }
});
