(() => {
  'use strict';

  const wrapper = document.querySelector('[data-bgm]');
  if (!wrapper || wrapper.dataset.bgmReady === '1') return;
  wrapper.dataset.bgmReady = '1';

  const audio = wrapper.querySelector('[data-bgm-audio]');
  const inline = wrapper.querySelector('[data-bgm-toggle]');
  if (!audio || !inline) return;

  const status = wrapper.querySelector('[data-bgm-status]');
  const dockStatus = document.createElement('span');
  const title = wrapper.dataset.title || '';
  const src = audio.getAttribute('src') || '';
  const CIRC = 2 * Math.PI * 22;
  const TARGET_VOLUME = 0.15;

  const dock = document.createElement('div');
  dock.className = 'article-bgm-dock';
  const dockBtn = inline.cloneNode(true);
  dockBtn.classList.remove('bgm-disc--inline');
  dockBtn.classList.add('bgm-disc--dock');
  dockBtn.removeAttribute('data-bgm-toggle');
  dockBtn.setAttribute('data-bgm-dock-toggle', '');
  dockStatus.className = 'bgm-status bgm-status--dock';
  dockStatus.setAttribute('aria-hidden', 'true');
  dock.append(dockBtn, dockStatus);
  document.body.appendChild(dock);

  const buttons = [inline, dockBtn];
  const containers = [wrapper, dock];
  const ringValues = buttons
    .map((button) => button.querySelector('.bgm-ring__value'))
    .filter(Boolean);

  ringValues.forEach((ring) => {
    ring.style.strokeDasharray = String(CIRC);
    ring.style.strokeDashoffset = String(CIRC);
  });

  let state = 'idle';
  let interacted = false;
  let fadeFrame = 0;
  let announceTimer = 0;
  let lastPct = -1;

  try {
    audio.volume = TARGET_VOLUME;
  } catch (error) {
    /* iOS may expose a read-only volume. */
  }

  const setText = (text) => {
    status.textContent = text;
    dockStatus.textContent = text;
  };

  const setBusy = (busy) => {
    buttons.forEach((button) => button.setAttribute('aria-busy', busy ? 'true' : 'false'));
  };

  const setPressed = (pressed) => {
    buttons.forEach((button) => button.setAttribute('aria-pressed', pressed ? 'true' : 'false'));
  };

  const setLabel = (label) => {
    buttons.forEach((button) => button.setAttribute('aria-label', label));
  };

  const setFlag = (name, on) => {
    containers.forEach((element) => element.classList.toggle(name, on));
    buttons.forEach((button) => button.classList.toggle(name, on));
  };

  const clearAnnounce = () => {
    window.clearTimeout(announceTimer);
    announceTimer = 0;
    containers.forEach((element) => element.classList.remove('is-announce'));
  };

  const setState = (next) => {
    state = next;
    setFlag('is-loading', next === 'loading');
    setFlag('is-buffering', next === 'buffering');
    setFlag('is-error', next === 'error');
    setFlag('is-playing', next === 'playing');
    if (next !== 'playing') clearAnnounce();
  };

  const setIndeterminate = (on) => {
    buttons.forEach((button) => button.classList.toggle('is-indeterminate', on));
  };

  const resetRing = () => {
    lastPct = -1;
    ringValues.forEach((ring) => {
      ring.style.strokeDashoffset = String(CIRC);
    });
  };

  const announce = (text, duration = 1200) => {
    setText(text);
    containers.forEach((element) => element.classList.add('is-announce'));
    window.clearTimeout(announceTimer);
    announceTimer = window.setTimeout(() => {
      containers.forEach((element) => element.classList.remove('is-announce'));
      if (state === 'playing') setText('');
    }, duration);
  };

  const updateProgress = () => {
    if (!interacted || (state !== 'loading' && state !== 'buffering')) return;

    const duration = audio.duration;
    let progress = -1;

    if (Number.isFinite(duration) && duration > 0 && audio.buffered.length) {
      try {
        progress = Math.min(1, Math.max(0, audio.buffered.end(audio.buffered.length - 1) / duration));
      } catch (error) {
        progress = -1;
      }
    }

    if (progress < 0) {
      setIndeterminate(true);
      setText(state === 'buffering' ? '缓冲中…' : '加载中…');
      return;
    }

    setIndeterminate(false);
    ringValues.forEach((ring) => {
      ring.style.strokeDashoffset = String(CIRC * (1 - progress));
    });

    const rounded = Math.round(progress * 100);
    if (lastPct < 0 || rounded === 100 || rounded - lastPct >= 10) {
      lastPct = rounded;
      setText(`${state === 'buffering' ? '缓冲中' : '加载中'} ${rounded}%`);
    }
  };

  const stopFade = () => {
    if (fadeFrame) window.cancelAnimationFrame(fadeFrame);
    fadeFrame = 0;
  };

  const fadeIn = () => {
    stopFade();
    try {
      audio.volume = 0;
    } catch (error) {
      return;
    }

    const start = performance.now();
    const step = (now) => {
      if (state !== 'playing') return;
      const ratio = Math.min(1, (now - start) / 400);
      try {
        audio.volume = TARGET_VOLUME * ratio;
      } catch (error) {
        /* Ignore read-only volume. */
      }
      if (ratio < 1) fadeFrame = window.requestAnimationFrame(step);
    };

    fadeFrame = window.requestAnimationFrame(step);
  };

  const fail = () => {
    setState('error');
    setPressed(false);
    setBusy(false);
    setIndeterminate(false);
    setLabel(`重试播放《${title}》`);
    setText('加载失败 · 点击重试');
    stopFade();
  };

  const play = () => {
    interacted = true;
    wrapper.classList.add('is-started');

    if (audio.error) {
      try {
        audio.src = src;
        audio.load();
      } catch (error) {
        fail();
        return;
      }
    }

    if (audio.readyState < 3) {
      setState('loading');
      setBusy(true);
      setLabel(`正在加载《${title}》`);
      setIndeterminate(true);
      resetRing();
      setText('加载中…');
    }

    const request = audio.play();
    if (request && typeof request.catch === 'function') {
      request.catch(() => {
        if (state !== 'playing') fail();
      });
    }
  };

  const toggle = () => {
    if (state === 'loading' || state === 'buffering') return;
    if (state === 'playing') {
      audio.pause();
      return;
    }
    play();
  };

  buttons.forEach((button) => button.addEventListener('click', toggle));

  audio.addEventListener('loadstart', () => {
    if (!interacted) return;
    setState('loading');
    setBusy(true);
    setLabel(`正在加载《${title}》`);
    setIndeterminate(true);
    resetRing();
    setText('加载中…');
  });

  audio.addEventListener('progress', updateProgress);
  audio.addEventListener('loadedmetadata', updateProgress);
  audio.addEventListener('canplay', () => {
    if (interacted && state === 'loading') updateProgress();
  });

  audio.addEventListener('playing', () => {
    if (!interacted) return;
    setState('playing');
    setPressed(true);
    setBusy(false);
    setIndeterminate(false);
    setLabel(`暂停《${title}》`);
    announce('播放中');
    fadeIn();
  });

  audio.addEventListener('waiting', () => {
    if (!interacted || state === 'paused' || state === 'error') return;
    const stalled = state === 'playing';
    setState(stalled ? 'buffering' : 'loading');
    setBusy(true);
    setIndeterminate(true);
    setText(stalled ? '缓冲中…' : '加载中…');
  });

  audio.addEventListener('pause', () => {
    if (!interacted || state === 'error' || audio.ended) return;
    setState('paused');
    setPressed(false);
    setBusy(false);
    setIndeterminate(false);
    setLabel(`播放《${title}》`);
    setText('');
    stopFade();
  });

  audio.addEventListener('error', () => {
    if (!interacted) return;
    fail();
  });

  const schedule = (callback) => {
    if ('requestIdleCallback' in window) {
      window.requestIdleCallback(callback, { timeout: 2000 });
    } else {
      window.setTimeout(callback, 800);
    }
  };

  const preload = () => {
    if (interacted || !src) return;
    try {
      audio.preload = 'auto';
      audio.load();
    } catch (error) {
      /* The click path will retry and surface a clear error. */
    }
  };

  if (document.readyState === 'complete') {
    schedule(preload);
  } else {
    window.addEventListener('load', () => schedule(preload), { once: true });
  }

  const setDockVisible = (visible) => {
    dock.classList.toggle('is-visible', visible);
  };

  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(
      (entries) => {
        setDockVisible(!entries[0].isIntersecting);
      },
      { threshold: 0 },
    );
    observer.observe(inline);
  } else {
    let ticking = false;
    const onScroll = () => {
      if (ticking) return;
      ticking = true;
      window.requestAnimationFrame(() => {
        const rect = inline.getBoundingClientRect();
        setDockVisible(rect.bottom < 0 || rect.top > window.innerHeight);
        ticking = false;
      });
    };
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }
})();
