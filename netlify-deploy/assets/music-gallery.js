(() => {
  const gallery = document.querySelector('#music');
  if (!gallery) return;
  const motionToggle = gallery.querySelector('.music-motion-toggle');

  if ('IntersectionObserver' in window) {
    new IntersectionObserver(([entry]) => {
      gallery.classList.toggle('is-in-view', entry.isIntersecting);
    }).observe(gallery);
  }

  motionToggle.hidden = false;
  motionToggle.addEventListener('click', () => {
    const paused = !gallery.classList.contains('is-paused');
    gallery.classList.toggle('is-paused', paused);
    motionToggle.setAttribute('aria-pressed', String(paused));
    motionToggle.textContent = paused ? 'הפעלת התנועה' : 'עצירת התנועה';
  });

  const cards = [...gallery.querySelectorAll('.music-card')];
  const shuffle = gallery.querySelector('.music-shuffle');
  if (cards.length < 2) return;

  let lastPick;
  cards.forEach(card => card.addEventListener('click', () => {
    lastPick?.classList.remove('is-selected');
    lastPick = card;
    card.classList.add('is-selected');
  }));
  shuffle.hidden = false;
  shuffle.addEventListener('click', () => {
    const choices = cards.filter(card => card !== lastPick);
    choices[Math.floor(Math.random() * choices.length)].click();
  });
})();
