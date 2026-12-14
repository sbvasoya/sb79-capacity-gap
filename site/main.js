// Highlight the section in the left rail that is currently on screen.
const links = document.querySelectorAll(".rail a");
const byId = {};
links.forEach((a) => { byId[a.getAttribute("href").slice(1)] = a; });

const observer = new IntersectionObserver((entries) => {
  entries.forEach((entry) => {
    if (!entry.isIntersecting) return;
    links.forEach((a) => a.classList.remove("is-active"));
    const link = byId[entry.target.id];
    if (link) link.classList.add("is-active");
  });
}, { rootMargin: "-30% 0px -60% 0px" });

document.querySelectorAll("main > section[id]").forEach((s) => observer.observe(s));
