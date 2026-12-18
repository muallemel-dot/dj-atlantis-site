(() => {
  const strip = document.querySelector(".home-video-strip");
  const reducedMotion = () => matchMedia("(prefers-reduced-motion: reduce)").matches || document.body.classList.contains("a11y-reduced-motion");

  if (strip) {
    const cards = [...strip.querySelectorAll(".home-video-card")];
    let active = 0;
    let autoplay = null;
    let inView = !("IntersectionObserver" in window);
    let hovering = false;
    let pointer = null;
    let dragged = false;
    const previous = document.querySelector(".video-strip-prev");
    const next = document.querySelector(".video-strip-next");

    const render = () => {
      cards.forEach((card, index) => {
        let position = index - active;
        if (position > cards.length / 2) position -= cards.length;
        if (position < -cards.length / 2) position += cards.length;
        const depth = Math.abs(position);
        const visible = depth <= 3;
        card.dataset.position = String(position);
        card.style.setProperty("--video-x", `${position * 78}%`);
        card.style.setProperty("--video-z", `${-depth * 135}px`);
        card.style.setProperty("--video-rotate", `${position * -26}deg`);
        card.style.setProperty("--video-scale", String(Math.max(0.5, 1 - depth * 0.17)));
        card.style.setProperty("--video-opacity", visible ? String(1 - depth * 0.27) : "0");
        card.style.setProperty("--video-visibility", visible ? "visible" : "hidden");
        card.style.setProperty("--video-pointer", visible ? "auto" : "none");
        card.style.setProperty("--video-display", visible ? "block" : "none");
        card.style.zIndex = String(10 - depth);
        card.tabIndex = position === 0 ? 0 : -1;
        card.setAttribute("aria-hidden", String(!visible));
      });
    };

    const stopAutoplay = () => {
      clearInterval(autoplay);
      autoplay = null;
    };

    const startAutoplay = () => {
      stopAutoplay();
      if (!inView || hovering || pointer || reducedMotion()) return;
      autoplay = setInterval(() => {
        if (document.hidden || reducedMotion() || strip.contains(document.activeElement)) return;
        active = (active + 1) % cards.length;
        render();
      }, 2800);
    };

    const move = (step) => {
      active = (active + step + cards.length) % cards.length;
      render();
      startAutoplay();
    };

    strip.classList.add("is-3d");
    render();
    if ("IntersectionObserver" in window) {
      new IntersectionObserver(([entry]) => {
        inView = entry.intersectionRatio >= 0.5;
        startAutoplay();
      }, { threshold: 0.5 }).observe(strip);
    } else {
      startAutoplay();
    }
    strip.addEventListener("pointerenter", (event) => {
      hovering = event.pointerType === "mouse";
      stopAutoplay();
    });
    strip.addEventListener("pointerleave", () => {
      hovering = false;
      startAutoplay();
    });
    strip.addEventListener("focusin", stopAutoplay);
    strip.addEventListener("focusout", startAutoplay);
    strip.addEventListener("intro-ended", () => {
      if (pointer || strip.contains(document.activeElement) || reducedMotion()) return;
      active = 0;
      render();
      startAutoplay();
    });
    previous?.addEventListener("click", () => move(-1));
    next?.addEventListener("click", () => move(1));
    strip.addEventListener("keydown", (event) => {
      if (event.altKey || event.ctrlKey || event.metaKey || !["ArrowLeft", "ArrowRight"].includes(event.key)) return;
      event.preventDefault();
      move(event.key === "ArrowLeft" ? 1 : -1);
      cards[active].focus({ preventScroll: true });
    });
    strip.addEventListener("dragstart", (event) => event.preventDefault());
    strip.addEventListener("pointerdown", (event) => {
      if (!event.isPrimary || event.button !== 0) return;
      if (event.pointerType === "mouse") event.preventDefault();
      pointer = { id: event.pointerId, x: event.clientX, y: event.clientY };
      dragged = false;
      stopAutoplay();
      event.target.setPointerCapture(event.pointerId);
    });
    strip.addEventListener("pointermove", (event) => {
      if (event.pointerId !== pointer?.id) return;
      const dx = event.clientX - pointer.x;
      if (!dragged) {
        if (Math.abs(dx) < 8 || Math.abs(dx) <= Math.abs(event.clientY - pointer.y)) return;
        dragged = true;
        strip.classList.add("is-dragging");
      }
      strip.style.setProperty("--drag-x", dx + "px");
    });
    const finishDrag = (event) => {
      if (event.pointerId !== pointer?.id) return;
      const dx = event.clientX - pointer.x;
      pointer = null;
      strip.classList.remove("is-dragging");
      strip.style.removeProperty("--drag-x");
      if (dragged && event.type === "pointerup" && Math.abs(dx) >= 36) {
        move(dx < 0 ? 1 : -1);
      } else {
        startAutoplay();
      }
    };
    strip.addEventListener("pointerup", finishDrag);
    strip.addEventListener("pointercancel", finishDrag);
    strip.addEventListener("lostpointercapture", finishDrag);
    strip.addEventListener("click", (event) => {
      if (dragged && event.detail) event.preventDefault();
    });
  }

  const selectedId = new URLSearchParams(location.search).get("watch");
  if (!selectedId || !/^[A-Za-z0-9_-]{6,20}$/.test(selectedId)) return;

  const featured = document.querySelector(".featured-event");
  const featuredFacade = featured?.querySelector(".youtube-facade");
  const selectedFacade = [...document.querySelectorAll(".video-card .youtube-facade")].find((facade) => facade.dataset.youtubeSrc.includes(`/embed/${selectedId}?`));
  if (!featured || !featuredFacade || !selectedFacade) return;

  const selectedCard = selectedFacade.closest(".video-card");
  const selectedTitle = selectedCard?.querySelector("h3");
  const featuredTitle = featured.querySelector("#featured-title");
  const selectedLink = selectedCard?.querySelector(".text-link");
  const featuredLink = featured.querySelector(".text-link");
  if (!selectedTitle || !featuredTitle || !selectedLink || !featuredLink) return;

  // Swap the two videos so a direct gallery link still leaves every film available once.
  featured.classList.add("is-selected");
  const poster = selectedFacade.querySelector("img");
  const originalPoster = featuredFacade.querySelector("img");
  poster?.setAttribute("loading", "eager");
  poster?.setAttribute("fetchpriority", "high");
  originalPoster?.setAttribute("loading", "lazy");
  originalPoster?.removeAttribute("fetchpriority");
  selectedFacade.replaceWith(featuredFacade);
  featured.querySelector(".video-player").append(selectedFacade);
  const originalTitle = featuredTitle.textContent;
  featuredTitle.replaceChildren(...selectedTitle.childNodes);
  selectedTitle.textContent = originalTitle;
  selectedCard.querySelector(".event-tags")?.remove();
  selectedLink.replaceWith(featuredLink);
  featured.querySelector(".featured-copy").append(selectedLink);

  // Keep the remaining recommendations ahead of the original opener.
  const picks = [...selectedCard.parentElement.children].slice(0, 4);
  if (picks.includes(selectedCard)) picks[picks.length - 1].after(selectedCard);
})();
