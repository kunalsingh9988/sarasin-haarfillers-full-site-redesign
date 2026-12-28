const menuToggle = document.querySelector('.menu-toggle');
const mobileMenu = document.querySelector('#mobile-menu');

if (menuToggle && mobileMenu) {
  const mobileViewport = window.matchMedia('(max-width: 1160px)');
  const setOpen = (open, restoreFocus = false) => {
    mobileMenu.hidden = !open;
    menuToggle.setAttribute('aria-expanded', String(open));
    menuToggle.setAttribute('aria-label', open ? 'Sluit menu' : 'Open menu');
    if (restoreFocus) menuToggle.focus();
  };

  const isInside = (target) => mobileMenu.contains(target) || menuToggle.contains(target);
  const current = [...mobileMenu.querySelectorAll('.mobile-nav-link')].find((link) => {
    return link.origin === location.origin &&
      (location.pathname === link.pathname || location.pathname.startsWith(link.pathname));
  });
  if (current) current.setAttribute('aria-current', current.pathname === location.pathname ? 'page' : 'location');

  menuToggle.addEventListener('click', () => setOpen(mobileMenu.hidden));
  mobileMenu.addEventListener('click', (event) => {
    if (event.target.closest('a')) setOpen(false);
  });
  document.addEventListener('click', (event) => {
    if (!mobileMenu.hidden && !isInside(event.target)) setOpen(false);
  });
  document.addEventListener('focusin', (event) => {
    if (!mobileMenu.hidden && !isInside(event.target)) setOpen(false);
  });
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && !mobileMenu.hidden) {
      event.preventDefault();
      setOpen(false, true);
    }
  });
  mobileViewport.addEventListener('change', (event) => {
    if (!event.matches) setOpen(false);
  });
}

document.querySelectorAll('.home-videos, .clinic-video-gallery').forEach((videoGallery) => {
  const videoDialog = videoGallery.querySelector('dialog');
  if (!videoDialog?.showModal) return;
  const player = videoDialog.querySelector('.video-dialog-player');
  const title = videoDialog.querySelector('h3');
  const source = videoDialog.querySelector('.video-dialog-source');
  const description = videoDialog.querySelector('.video-dialog-description');
  let opener;

  videoGallery.addEventListener('click', (event) => {
    const card = event.target.closest('.video-preview');
    if (!card || event.defaultPrevented || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;

    event.preventDefault();
    opener = card;
    const copy = card.closest('figure')?.querySelector('figcaption') || card;
    title.textContent = copy.querySelector('strong').textContent;
    description.textContent = copy.querySelector('.video-preview-description').textContent;
    source.href = card.href;

    const youtubeId = card.dataset.youtube;
    const media = document.createElement(youtubeId ? 'iframe' : 'video');
    if (youtubeId) {
      media.title = title.textContent;
      media.allow = 'autoplay; encrypted-media; fullscreen; picture-in-picture';
      media.allowFullscreen = true;
      media.src = `https://www.youtube-nocookie.com/embed/${youtubeId}?autoplay=1&playsinline=1`;
    } else {
      media.setAttribute('aria-label', title.textContent);
      media.setAttribute('aria-describedby', description.id);
      media.controls = true;
      media.playsInline = true;
      media.src = card.href;
      media.poster = card.querySelector('img').src;
    }

    document.querySelectorAll("main video").forEach((video) => video.pause());
    player.replaceChildren(media);
    videoDialog.showModal();
    if (!youtubeId) media.play().catch(() => {});
  });

  videoDialog.querySelector('.video-dialog-close').addEventListener('click', () => videoDialog.close());
  videoDialog.addEventListener('close', () => {
    player.replaceChildren();
    opener?.focus({ preventScroll: true });
  });
});

document.querySelectorAll('.home-transformation, .consult-results').forEach((heroResults) => {
  const photos = [...heroResults.querySelectorAll('.transformation-images img')];
  const controls = heroResults.querySelector('.transformation-controls');
  const pause = heroResults.querySelector('.transformation-pause');
  const previous = heroResults.querySelector('.transformation-prev');
  const next = heroResults.querySelector('.transformation-next');
  const dots = [...heroResults.querySelectorAll('.transformation-dot')];
  const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
  let active = 0;
  let stopped = false;
  let inView = !('IntersectionObserver' in window);
  let timer;

  const show = (target) => {
    if (!photos[target].complete || !photos[target].naturalWidth) return;
    photos[active].hidden = true;
    dots[active]?.classList.remove('is-current');
    if (dots[active]?.matches('button')) dots[active].setAttribute('aria-pressed', 'false');
    photos[target].hidden = false;
    dots[target]?.classList.add('is-current');
    if (dots[target]?.matches('button')) dots[target].setAttribute('aria-pressed', 'true');
    active = target;
  };

  const advance = (direction = 1) => show((active + direction + photos.length) % photos.length);

  const sync = () => {
    const autoplay = !stopped && !motion.matches;
    if (pause) pause.hidden = !autoplay;
    clearInterval(timer);
    if (autoplay && inView && !document.hidden) timer = setInterval(advance, 3000);
  };

  const select = (direction) => {
    stopped = true;
    advance(direction);
    sync();
  };

  pause?.addEventListener('click', () => {
    stopped = true;
    next.focus();
    sync();
  });
  previous?.addEventListener('click', () => select(-1));
  next?.addEventListener('click', () => select(1));
  dots.forEach((dot, index) => {
    if (!dot.matches('button')) return;
    dot.addEventListener('click', () => {
      stopped = true;
      show(index);
      sync();
    });
  });
  motion.addEventListener('change', sync);

  document.addEventListener('visibilitychange', sync);
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(([entry]) => {
      inView = entry.isIntersecting;
      sync();
    });
    observer.observe(heroResults);
  }

  if (controls) controls.hidden = false;
  sync();
});

document.querySelectorAll('.follicle-video-player').forEach((player) => {
  const video = player.querySelector('video');
  const toggle = player.querySelector('button');
  const label = toggle.dataset.videoLabel;
  const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const play = () => video.play().catch(() => {});
  const updateLabel = () => {
    toggle.setAttribute('aria-label', `${video.paused ? 'Speel af' : 'Pauzeer'}: ${label}`);
  };
  const observer = 'IntersectionObserver' in window ? new IntersectionObserver(([entry]) => {
    if (!entry.isIntersecting) return;
    observer.disconnect();
    if (!motion.matches) play();
  }) : null;

  toggle.addEventListener('click', () => {
    observer?.disconnect();
    if (video.paused) play();
    else video.pause();
  });
  video.addEventListener('play', updateLabel);
  video.addEventListener('pause', updateLabel);
  updateLabel();
  toggle.hidden = false;

  if (observer) observer.observe(player);
  else if (!motion.matches) play();
});

document.querySelectorAll('.staff-reviews').forEach((section) => {
  const rail = section.querySelector('.staff-review-rail');
  const controls = section.querySelector('.staff-review-controls');
  const [previous, next] = controls.querySelectorAll('button');
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const updateControls = () => {
    const end = rail.scrollWidth - rail.clientWidth;
    controls.hidden = end <= 2;
    previous.disabled = rail.scrollLeft <= 2;
    next.disabled = rail.scrollLeft >= end - 2;
  };
  controls.addEventListener('click', (event) => {
    const button = event.target.closest('[data-review-step]');
    if (!button) return;
    const width = rail.firstElementChild.getBoundingClientRect().width;
    const gap = parseFloat(getComputedStyle(rail).columnGap);
    rail.scrollBy({
      left: Number(button.dataset.reviewStep) * (width + gap),
      behavior: reducedMotion.matches ? 'instant' : 'smooth',
    });
  });
  rail.addEventListener('scroll', updateControls, { passive: true });
  window.addEventListener('resize', updateControls);
  updateControls();
});

const revealCompactReference = () => {
  const id = location.hash.slice(1);
  if (!id) return;
  const reference = document.getElementById(id)?.closest('.compact-reference');
  if (reference && !reference.open) {
    reference.open = true;
    document.getElementById(id).scrollIntoView();
  }
};
window.addEventListener('hashchange', revealCompactReference);
revealCompactReference();

document.querySelectorAll('.mini-library').forEach(library => {
  const controls = library.querySelector('.rail-controls');
  const rail = library.querySelector('.video-preview-grid');
  if (!controls || !rail) return;
  const mobile = matchMedia('(max-width: 820px), (hover: none)');
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const cards = [...rail.children];
  if (!cards.length) return;

  let copies = [];
  let inView = !('IntersectionObserver' in window);
  let distance = 0;
  let offset = 0;
  let lastTime = 0;
  let frame = 0;

  const tick = time => {
    if (lastTime) {
      offset = (offset + Math.min(time - lastTime, 50) * 0.03) % distance;
      rail.scrollLeft = offset;
    }
    lastTime = time;
    frame = requestAnimationFrame(tick);
  };

  const sync = () => {
    const paused = !distance || !inView || document.hidden
      || library.matches(':hover, :focus-within') || library.querySelector('dialog[open]');
    if (paused) {
      cancelAnimationFrame(frame);
      frame = 0;
      lastTime = 0;
    } else if (!frame) {
      offset = rail.scrollLeft % distance;
      frame = requestAnimationFrame(tick);
    }
  };

  const layout = () => {
    if (distance) rail.scrollLeft %= distance;
    copies.forEach(copy => copy.remove());
    copies = [];
    distance = 0;
    controls.hidden = !mobile.matches;

    const looping = !mobile.matches && !motion.matches && rail.scrollWidth > rail.clientWidth + 1;
    rail.classList.toggle('is-looping', looping);
    if (looping) {
      copies = cards.map(card => {
        const copy = card.cloneNode(true);
        copy.setAttribute('aria-hidden', 'true');
        copy.tabIndex = -1;
        copy.querySelectorAll('[id]').forEach(node => node.removeAttribute('id'));
        return copy;
      });
      rail.append(...copies);
      distance = copies[0].getBoundingClientRect().left - cards[0].getBoundingClientRect().left;
      offset = rail.scrollLeft % distance;
    }
    sync();
  };

  controls.querySelectorAll('button').forEach((button, index) => {
    button.addEventListener('click', () => {
      const step = cards[0].offsetWidth + parseFloat(getComputedStyle(rail).gap);
      const end = rail.scrollWidth - rail.clientWidth;
      let left = rail.scrollLeft + (index ? step : -step);
      if (index && rail.scrollLeft >= end - 1) left = 0;
      if (!index && rail.scrollLeft <= 1) left = end;
      rail.scrollTo({ left, behavior: motion.matches ? 'instant' : 'smooth' });
    });
  });

  for (const event of ['pointerenter', 'pointerleave', 'focusin', 'focusout']) {
    library.addEventListener(event, () => requestAnimationFrame(sync));
  }
  library.querySelector('dialog')?.addEventListener('close', sync);
  document.addEventListener('visibilitychange', sync);
  mobile.addEventListener('change', layout);
  motion.addEventListener('change', layout);
  window.addEventListener('resize', layout);
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(([entry]) => {
      inView = entry.isIntersecting;
      sync();
    });
    observer.observe(rail);
  }
  layout();
});

document.querySelectorAll('.result-rail').forEach(section => {
  const controls = section.querySelector('.rail-controls');
  const rail = section.querySelector('.result-rail-track');
  const item = rail?.querySelector('.result-rail-item');
  if (!controls || !rail || !item) return;
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  controls.querySelectorAll('button').forEach((button, index) => {
    button.addEventListener('click', () => {
      const step = item.offsetWidth + parseFloat(getComputedStyle(rail).gap);
      const end = rail.scrollWidth - rail.clientWidth;
      let left = rail.scrollLeft + (index ? step : -step);
      if (index && rail.scrollLeft >= end - 1) left = 0;
      if (!index && rail.scrollLeft <= 1) left = end;
      rail.scrollTo({ left, behavior: motion.matches ? 'instant' : 'smooth' });
    });
  });
});
