const path = window.location.pathname.split("/").pop() || "index.html";

document.querySelectorAll("[data-nav]").forEach((link) => {
  const target = link.getAttribute("href");
  if (target === path || (path === "" && target === "index.html")) {
    link.classList.add("active");
  }
});
