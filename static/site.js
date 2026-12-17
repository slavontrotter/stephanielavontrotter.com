// Extras only. Without this script every show, photo and link can still be reached.

// Today in Portland, as 2027-01-23.
const today = (() => {
  const format = new Intl.DateTimeFormat("en-US", { timeZone: "America/Los_Angeles", year: "numeric", month: "2-digit", day: "2-digit" });
  const part = Object.fromEntries(format.formatToParts(new Date()).map(({ type, value }) => [type, value]));
  return `${part.year}-${part.month}-${part.day}`;
})();

document.querySelector("#year").textContent = today.slice(0, 4);

// Shows move from "upcoming" to the top of "past" the day after they happen.
const upcoming = document.querySelector("#upcoming-shows");
if (upcoming) {
  const finished = [...upcoming.children]
    .filter((show) => show.dataset.lastDay < today)
    .sort((a, b) => b.dataset.lastDay.localeCompare(a.dataset.lastDay));
  for (const show of finished) show.querySelector(".when").textContent = show.dataset.pastDate;
  document.querySelector("#past-shows").prepend(...finished);
  document.querySelector("#no-shows").hidden = upcoming.children.length > 0;
}

// Arrows and dots for a strip of photos. Returns a function that goes to a photo by number, starting from 0.
function startSlideshow(slideshow) {
  const strip = slideshow.querySelector(".slides");
  const dots = [...slideshow.querySelectorAll(".dots button")];
  let current = 0;

  const markDot = () => dots.forEach((dot, number) => dot.setAttribute("aria-current", number === current));

  const goTo = (number, behavior = "auto") => {
    const last = strip.children.length - 1;
    if (number < 0 || number > last) behavior = "instant"; // From one end straight to the other.
    current = number < 0 ? last : number > last ? 0 : number;
    strip.scrollTo({ left: strip.children[current].offsetLeft, behavior });
    markDot();
  };

  // Keep up when someone swipes instead.
  let settled;
  strip.addEventListener("scroll", () => {
    clearTimeout(settled);
    settled = setTimeout(() => {
      current = Math.round(strip.scrollLeft / strip.clientWidth);
      markDot();
    }, 100);
  });

  slideshow.querySelector(".previous").addEventListener("click", () => goTo(current - 1));
  slideshow.querySelector(".next").addEventListener("click", () => goTo(current + 1));
  dots.forEach((dot, number) => dot.addEventListener("click", () => goTo(number)));
  slideshow.addEventListener("keydown", (event) => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[event.key];
    if (!step || event.altKey || event.ctrlKey || event.metaKey) return; // With those keys, the arrows mean "back" and "forward".
    event.preventDefault();
    goTo(current + step);
  });

  for (const control of slideshow.querySelectorAll("[hidden]")) control.hidden = false;
  markDot();
  return goTo;
}

document.querySelectorAll("main > section > .slideshow").forEach(startSlideshow);

// Photos in a grid open full screen.
for (const grid of document.querySelectorAll("[data-viewer]")) {
  const links = [...grid.querySelectorAll("a")].sort((a, b) => a.dataset.number - b.dataset.number);
  const viewer = grid.nextElementSibling;

  viewer.querySelector(".slides").append(
    ...links.map((link) => {
      const figure = document.createElement("figure");
      const photo = link.querySelector("img").cloneNode();
      photo.sizes = "100vw";
      figure.append(photo);
      const caption = link.parentElement.querySelector("figcaption");
      if (caption) figure.append(caption.cloneNode(true));
      return figure;
    }),
  );
  const goTo = startSlideshow(viewer.querySelector(".slideshow"));

  links.forEach((link, number) =>
    link.addEventListener("click", (event) => {
      if (event.ctrlKey || event.metaKey || event.shiftKey) return; // They want a new tab.
      event.preventDefault();
      viewer.showModal();
      goTo(number, "instant");
    }),
  );
  viewer.addEventListener("click", (event) => {
    if (event.target.closest(".close") || !event.target.closest("img, button")) viewer.close();
  });
}

// The phone menu covers the page, so close it when the keyboard moves on to something behind it.
const menu = document.querySelector("#menu");
menu.addEventListener("focusout", ({ relatedTarget }) => {
  if (relatedTarget && !menu.contains(relatedTarget)) menu.hidePopover();
});
// Going back to a page shouldn't show it still open.
addEventListener("pagehide", () => menu.hidePopover?.());
